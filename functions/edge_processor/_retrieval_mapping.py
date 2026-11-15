"""Map of the reference repository, for the retrieval workflow (yaml_instance/retrieval_mapping.yaml).

Static analysis only: the reference is never imported or executed. Call graph, routes and ORM use come from pythograph.

Output files, all in <retrieval>/map/:
  tree.json, modules.json, framework_links.json, models.json, models_builtin.json, models_catalog.txt,
  routes.json, schema.json, graph.json
"""
import ast
import datetime
import json
import os
import subprocess
import sys
import time
from pathlib import Path

EXCL_DIRS = {"migrations", "tests", "test", "static", "node_modules", "venv", ".venv", "__pycache__"}
KEEP_OTHER = (".md", ".html", ".txt", ".toml")


# --------------------------------------------------------------------------------------------------------------------
# Clone (git, partial clone of the backend folder only)
# --------------------------------------------------------------------------------------------------------------------
def _git(args, cwd=None):
    r = subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(f"git {' '.join(args)} failed: {r.stderr.strip()[-800:]}")
    return r.stdout.strip()


def clone_reference(url, commit, backend_root, dest):
    """Clone `url` into `dest` and check out `commit`, materializing only `backend_root` (sparse checkout).
    A `backend_root` of "" or "." means the whole repository: no sparse checkout, since "git sparse-checkout set ."
    brings only the files at the root, without subfolders."""
    whole = (backend_root or "").strip() in ("", ".", "./")
    dest = Path(dest)
    if (dest / ".git").exists():
        head = _git(["rev-parse", "HEAD"], cwd=dest)
        if head.startswith(commit) or commit.startswith(head):
            return head
        raise RuntimeError(f"{dest} already holds another commit ({head}); remove it or use a new session")
    dest.parent.mkdir(parents=True, exist_ok=True)
    _git(["-c", "core.longpaths=true", "clone", "--filter=blob:none", "--no-checkout", url, str(dest)])
    _git(["config", "core.longpaths", "true"], cwd=dest)
    if not whole:
        _git(["sparse-checkout", "set", backend_root], cwd=dest)
    _git(["checkout", "--quiet", commit], cwd=dest)
    head = _git(["rev-parse", "HEAD"], cwd=dest)
    if not whole and not (dest / backend_root).is_dir():
        raise RuntimeError(f"backend root '{backend_root}' not found in {url} at {commit}")
    return head


# --------------------------------------------------------------------------------------------------------------------
# Code tree
# --------------------------------------------------------------------------------------------------------------------
def _seg(src, node):
    return ast.get_source_segment(src, node) or ""


def _signature(src, node):
    decos = ["@" + _seg(src, d) for d in node.decorator_list]
    if isinstance(node, ast.ClassDef):
        bases = ", ".join(_seg(src, b) for b in node.bases + node.keywords)
        head = f"class {node.name}({bases}):" if bases else f"class {node.name}:"
    else:
        a = ast.unparse(node.args)
        ret = f" -> {ast.unparse(node.returns)}" if node.returns else ""
        kw = "async def" if isinstance(node, ast.AsyncFunctionDef) else "def"
        head = f"{kw} {node.name}({a}){ret}:"
    return decos, head


def _class_attrs(src, node):
    out = []
    for b in node.body:
        if isinstance(b, (ast.Assign, ast.AnnAssign)):
            out.append({"line": b.lineno, "text": _seg(src, b).split("\n")[0][:200]})
    return out


def _rel(p, root):
    return os.path.relpath(p, root).replace(os.sep, "/")


def build_tree(root, out):
    """Modules, classes and functions with signatures, decorators and line spans; non-Python files kept for search."""
    modules, classes, functions, other = {}, {}, {}, []
    for dp, dns, fns in os.walk(root):
        dns[:] = [d for d in dns if d not in EXCL_DIRS and not d.startswith(".")]
        for fn in fns:
            p = os.path.join(dp, fn); rel = _rel(p, root)
            if os.path.getsize(p) > 10 * 1024 * 1024:
                continue
            if fn.endswith(".py") and not fn.startswith("test_"):
                src = open(p, encoding="utf-8-sig", errors="replace").read()
                try:
                    tree = ast.parse(src)
                except SyntaxError:
                    continue
                mid = rel[:-3].replace("/", ".").removesuffix(".__init__")
                m = {"path": rel, "doc": (ast.get_docstring(tree) or "")[:200], "lines": len(src.splitlines()),
                     "classes": [], "functions": [], "imports": []}
                for n in tree.body:
                    if isinstance(n, (ast.Import, ast.ImportFrom)):
                        m["imports"].append(_seg(src, n))
                for n in ast.walk(tree):
                    if isinstance(n, ast.ClassDef):
                        cid = f"{rel}#{n.name}"; d, h = _signature(src, n)
                        methods = []
                        for b in n.body:
                            if isinstance(b, (ast.FunctionDef, ast.AsyncFunctionDef)):
                                fid = f"{rel}#{n.name}.{b.name}"; dd, hh = _signature(src, b)
                                functions[fid] = {"module": rel, "class": n.name, "name": b.name, "decorators": dd,
                                                  "header": hh, "start": min([b.lineno] + [x.lineno for x in b.decorator_list]),
                                                  "end": b.end_lineno, "doc": (ast.get_docstring(b) or "")[:200]}
                                methods.append(fid)
                        classes[cid] = {"module": rel, "name": n.name, "decorators": d, "header": h,
                                        "start": min([n.lineno] + [x.lineno for x in n.decorator_list]), "end": n.end_lineno,
                                        "doc": (ast.get_docstring(n) or "")[:200], "attributes": _class_attrs(src, n),
                                        "methods": methods}
                        m["classes"].append(cid)
                for n in tree.body:
                    if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)):
                        fid = f"{rel}#{n.name}"; dd, hh = _signature(src, n)
                        functions[fid] = {"module": rel, "class": None, "name": n.name, "decorators": dd, "header": hh,
                                          "start": min([n.lineno] + [x.lineno for x in n.decorator_list]), "end": n.end_lineno,
                                          "doc": (ast.get_docstring(n) or "")[:200]}
                        m["functions"].append(fid)
                modules[mid] = m
            elif fn.endswith(KEEP_OTHER) or fn.startswith("requirements"):
                other.append({"path": rel, "bytes": os.path.getsize(p)})
    json.dump({"modules": modules, "classes": classes, "functions": functions, "other_files": other},
              open(os.path.join(out, "tree.json"), "w", encoding="utf-8"), indent=0)
    rels = [m["path"] for m in modules.values()]
    edges = sorted(map(list, resolve_imports(root, rels)))
    json.dump({"edges": edges, "source": "import_resolver"}, open(os.path.join(out, "modules.json"), "w", encoding="utf-8"))
    return {"modules": len(modules), "classes": len(classes), "functions": len(functions), "import_edges": len(edges)}


# --------------------------------------------------------------------------------------------------------------------
# Import resolver: absolute and relative imports, including namespace packages (folders without __init__.py)
# --------------------------------------------------------------------------------------------------------------------
def module_id(relpath):
    p = relpath[:-3].replace("/", ".").replace(os.sep, ".")
    return p[: -len(".__init__")] if p.endswith(".__init__") else p


def resolve_imports(root, relpaths):
    ids = {module_id(r): r for r in relpaths}
    edges = set()
    for rel in relpaths:
        mid = module_id(rel)
        is_pkg = rel.endswith("__init__.py")
        pkg = mid if is_pkg else (mid.rsplit(".", 1)[0] if "." in mid else "")
        try:
            tree = ast.parse(open(os.path.join(root, rel), encoding="utf-8-sig", errors="replace").read())
        except SyntaxError:
            continue
        for n in ast.walk(tree):
            if isinstance(n, ast.Import):
                for a in n.names:
                    if a.name in ids:
                        edges.add((mid, a.name))
            elif isinstance(n, ast.ImportFrom):
                if n.level:
                    if not pkg:
                        continue
                    parts = pkg.split(".") if pkg else []
                    up = n.level - 1
                    if up >= len(parts):   # beyond the top-level package: ImportError in Python
                        continue
                    parts = parts[: len(parts) - up] if up else parts
                    base = ".".join(parts + ([n.module] if n.module else []))
                else:
                    base = n.module or ""
                for a in n.names:
                    cand = f"{base}.{a.name}" if base else a.name
                    if a.name != "*" and cand in ids:
                        edges.add((mid, cand))
                    elif base in ids:
                        edges.add((mid, base))
    return {(a, b) for a, b in edges if a != b}


# --------------------------------------------------------------------------------------------------------------------
# Framework links R0-R4
# --------------------------------------------------------------------------------------------------------------------
R1_ATTRS = {"serializer_class", "permission_classes", "authentication_classes", "throttle_classes", "parser_classes",
            "renderer_classes", "pagination_class", "filter_backends", "form_class", "model"}
R1_DECOS = {"permission_classes", "authentication_classes", "throttle_classes"}
R3_KEYS = {"MIDDLEWARE", "AUTHENTICATION_BACKENDS"}
DJANGO_SIGNALS = {"pre_init", "post_init", "pre_save", "post_save", "pre_delete", "post_delete", "m2m_changed",
                  "class_prepared", "pre_migrate", "post_migrate", "request_started", "request_finished",
                  "got_request_exception", "setting_changed", "template_rendered", "connection_created",
                  "user_logged_in", "user_logged_out", "user_login_failed"}
R4_FUNCS = {"render_to_string", "get_template", "select_template", "render", "TemplateResponse"}


def framework_links(root, out):
    T = json.load(open(os.path.join(out, "tree.json"), encoding="utf-8"))
    project_tops = {mid.split(".")[0] for mid in T["modules"]}
    templates = [o["path"] for o in T["other_files"] if "templates/" in o["path"]]

    def project_string(s):
        return s.split(".")[0] in project_tops

    def match_template(name):
        hits = [t for t in templates if t.endswith("templates/" + name)]
        return hits[0] if hits else None

    mods = dict(T["modules"])
    path_of = {mid: m["path"] for mid, m in mods.items()}
    defined, aliases, trees = {}, {}, {}
    for mid, m in mods.items():
        tr = ast.parse(open(os.path.join(root, m["path"]), encoding="utf-8-sig", errors="replace").read()); trees[mid] = tr
        defined[mid] = {n.name for n in tr.body if isinstance(n, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef))}
        al = {}
        pkg = mid if m["path"].endswith("__init__.py") else mid.rsplit(".", 1)[0] if "." in mid else ""
        for n in ast.walk(tr):
            if isinstance(n, ast.Import):
                for a in n.names:
                    al[a.asname or a.name.split(".")[0]] = ("mod", a.name if a.asname else a.name.split(".")[0])
            elif isinstance(n, ast.ImportFrom):
                base = n.module or ""
                if n.level:
                    parts = pkg.split(".") if pkg else []
                    up = n.level - 1
                    if up >= len(parts):   # invalid relative import (beyond the top-level package): no alias
                        continue
                    parts = parts[: len(parts) - up] if up else parts
                    base = ".".join(parts + ([n.module] if n.module else []))
                for a in n.names:
                    if a.name != "*":
                        al[a.asname or a.name] = ("from", base, a.name)
        aliases[mid] = al

    def resolve_symbol(mid, name, depth=0):
        if depth > 8 or mid not in mods:
            return None
        if name in defined[mid]:
            return f"{path_of[mid]}#{name}"
        a = aliases[mid].get(name)
        if not a or a[0] != "from":
            return None
        base, attr = a[1], a[2]
        if f"{base}.{attr}" in mods:
            return None
        return resolve_symbol(base, attr, depth + 1)

    def resolve_expr(mid, node):
        if isinstance(node, ast.Name):
            return resolve_symbol(mid, node.id)
        if isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name):
            a = aliases[mid].get(node.value.id)
            if a:
                target_mod = a[1] if a[0] == "mod" else (f"{a[1]}.{a[2]}" if f"{a[1]}.{a[2]}" in mods else None)
                if target_mod:
                    return resolve_symbol(target_mod, node.attr)
        return None

    def resolve_dotted_string(s):
        if "." not in s:
            return None
        modp, name = s.rsplit(".", 1)
        return resolve_symbol(modp, name) if modp in mods else None

    def elements(v):
        return v.elts if isinstance(v, (ast.List, ast.Tuple, ast.Set)) else [v]

    edges, stats = [], {r: [0, 0] for r in ("R1", "R2", "R3", "R4")}
    unresolved = []

    def add(rule, frm, to, kind, line, expr=None):
        stats[rule][1] += 1
        if not to:
            unresolved.append({"rule": rule, "from": frm, "kind": kind, "line": line, "expr": expr})
        if to:
            stats[rule][0] += 1; edges.append({"from": frm, "to": to, "kind": kind, "rule": rule, "line": line})

    for mid, tr in trees.items():
        p = path_of[mid]

        def walk(node, owner):
            for ch in ast.iter_child_nodes(node):
                if isinstance(ch, ast.ClassDef):
                    q = f"{owner.split('#')[1]}.{ch.name}" if "#" in owner and not owner.endswith("#<module>") else ch.name
                    own = f"{p}#{q}"
                    for b in ch.body:
                        if isinstance(b, ast.Assign):
                            for t in b.targets:
                                if isinstance(t, ast.Name) and t.id in R1_ATTRS and t.id != "model" or (isinstance(t, ast.Name) and t.id == "model" and ch.name != "Meta"):
                                    for e in elements(b.value):
                                        if isinstance(e, (ast.Name, ast.Attribute)):
                                            add("R1", own, resolve_expr(mid, e), f"attr:{t.id}", b.lineno, ast.unparse(e))
                                if isinstance(t, ast.Name) and t.id == "template_name" and isinstance(b.value, ast.Constant) and isinstance(b.value.value, str):
                                    add("R4", own, match_template(b.value.value), "template", b.lineno)
                        if isinstance(b, ast.ClassDef) and b.name == "Meta":
                            for mb in b.body:
                                if isinstance(mb, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "model" for t in mb.targets):
                                    add("R1", own, resolve_expr(mid, mb.value), "meta:model", mb.lineno, ast.unparse(mb.value))
                    walk(ch, own)
                elif isinstance(ch, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    q = f"{owner.split('#')[1]}.{ch.name}" if "#" in owner and not owner.endswith("#<module>") else ch.name
                    own = f"{p}#{q}"
                    for d in ch.decorator_list:
                        if isinstance(d, ast.Call):
                            fn = d.func.id if isinstance(d.func, ast.Name) else d.func.attr if isinstance(d.func, ast.Attribute) else ""
                            if fn in R1_DECOS and d.args:
                                for e in elements(d.args[0]):
                                    if isinstance(e, (ast.Name, ast.Attribute)):
                                        add("R1", own, resolve_expr(mid, e), f"decorator:{fn}", d.lineno, ast.unparse(e))
                            if fn == "receiver":
                                sig = ast.unparse(d.args[0]) if d.args else "?"
                                sender = next((k.value for k in d.keywords if k.arg == "sender"), None)
                                src_id = resolve_expr(mid, sender) if sender is not None else f"signal:{sig}"
                                add("R2", src_id or f"signal:{sig}", own, f"signal:{sig}", d.lineno)
                    # R0: names in the body that resolve to a project class/function
                    seen = set()
                    local = {a.arg for a in ast.walk(ch.args) if isinstance(a, ast.arg)}
                    local |= {n.id for n in ast.walk(ch) if isinstance(n, ast.Name) and isinstance(n.ctx, (ast.Store, ast.Del))}
                    local |= {n.name for n in ast.walk(ch) if isinstance(n, ast.ExceptHandler) and n.name}
                    for sub in ast.walk(ch):
                        if isinstance(sub, ast.Name) and sub.id in local:
                            continue
                        tgt = None
                        if isinstance(sub, ast.Name) and isinstance(sub.ctx, ast.Load):
                            tgt = resolve_symbol(mid, sub.id)
                        elif isinstance(sub, ast.Attribute) and isinstance(sub.value, ast.Name):
                            tgt = resolve_expr(mid, sub)
                        if tgt and tgt != own and tgt not in seen:
                            seen.add(tgt); edges.append({"from": own, "to": tgt, "kind": "reference", "rule": "R0", "line": getattr(sub, "lineno", None)})
                    walk(ch, own)
                else:
                    if isinstance(ch, ast.Call):
                        fn = ch.func
                        name = fn.id if isinstance(fn, ast.Name) else fn.attr if isinstance(fn, ast.Attribute) else ""
                        if name == "connect" and isinstance(fn, ast.Attribute) and ch.args:
                            sig = ast.unparse(fn.value)
                            sender = next((k.value for k in ch.keywords if k.arg == "sender"), None)
                            handler = resolve_expr(mid, ch.args[0])
                            src_id = (resolve_expr(mid, sender) if sender is not None else None) or f"signal:{sig}"
                            if "signal" in sig.lower() or sig.split(".")[-1] in DJANGO_SIGNALS:
                                add("R2", src_id, handler, f"signal:{sig}", ch.lineno)
                        if name in R4_FUNCS:
                            args = ch.args[1:] if name in {"render", "TemplateResponse"} else ch.args
                            tn = next((k.value for k in ch.keywords if k.arg == "template_name"), args[0] if args else None)
                            if isinstance(tn, ast.Constant) and isinstance(tn.value, str):
                                add("R4", owner, match_template(tn.value), "template", ch.lineno)
                    walk(ch, owner)
        walk(tr, f"{p}#<module>")
        if "settings" in p:  # R3
            for n in tr.body:
                if isinstance(n, ast.Assign):
                    for t in n.targets:
                        if not isinstance(t, ast.Name):
                            continue
                        if t.id in R3_KEYS:
                            for e in elements(n.value):
                                if isinstance(e, ast.Constant) and isinstance(e.value, str) and project_string(e.value):
                                    add("R3", f"settings:{t.id}", resolve_dotted_string(e.value), f"settings:{t.id}", n.lineno)
                        if t.id == "REST_FRAMEWORK" and isinstance(n.value, ast.Dict):
                            for k, v in zip(n.value.keys, n.value.values):
                                key = k.value if isinstance(k, ast.Constant) else "?"
                                if not (key.startswith("DEFAULT_") or key == "EXCEPTION_HANDLER"):
                                    continue
                                for e in elements(v):
                                    if isinstance(e, ast.Constant) and isinstance(e.value, str) and project_string(e.value):
                                        add("R3", f"settings:REST_FRAMEWORK.{key}", resolve_dotted_string(e.value), f"settings:{key}", n.lineno)
    json.dump({"edges": edges, "stats": stats, "unresolved": unresolved},
              open(os.path.join(out, "framework_links.json"), "w", encoding="utf-8"), indent=0)
    return {r: f"{ok}/{tot}" for r, (ok, tot) in stats.items()}


# --------------------------------------------------------------------------------------------------------------------
# Model catalog and Django auth models used but not defined by the project
# --------------------------------------------------------------------------------------------------------------------
REL = {"ForeignKey", "OneToOneField", "ManyToManyField"}
AUTH_BUILTIN = {
    "AbstractBaseUser": ("django/contrib/auth/base_user.py", ["models.Model"], True,
                         [("password", "CharField", None), ("last_login", "DateTimeField", None)]),
    "PermissionsMixin": ("django/contrib/auth/models.py", ["models.Model"], True,
                         [("is_superuser", "BooleanField", None), ("groups", "ManyToManyField", "Group"),
                          ("user_permissions", "ManyToManyField", "Permission")]),
    "AbstractUser": ("django/contrib/auth/models.py", ["AbstractBaseUser", "PermissionsMixin"], True,
                     [("username", "CharField", None), ("first_name", "CharField", None), ("last_name", "CharField", None),
                      ("email", "EmailField", None), ("is_staff", "BooleanField", None), ("is_active", "BooleanField", None),
                      ("date_joined", "DateTimeField", None)]),
    "User": ("django/contrib/auth/models.py", ["AbstractUser"], False, []),
}


def _auth_user_model(root):
    vals = set()
    for d, dirs, files in os.walk(root):
        dirs[:] = [x for x in dirs if x not in EXCL_DIRS]
        for fn in files:
            if not fn.endswith(".py"):
                continue
            src = open(os.path.join(d, fn), encoding="utf-8-sig", errors="replace").read()
            if "AUTH_USER_MODEL" not in src:
                continue
            try:
                tree = ast.parse(src)
            except SyntaxError:
                continue
            for n in tree.body:
                if isinstance(n, ast.Assign) and any(getattr(t, "id", "") == "AUTH_USER_MODEL" for t in n.targets):
                    vals.add(n.value.value if isinstance(n.value, ast.Constant) else "undetermined")
    return None if not vals else vals.pop() if len(vals) == 1 else "undetermined"


def models_catalog(root, out):
    T = json.load(open(os.path.join(out, "tree.json"), encoding="utf-8"))
    info = {}
    for cid, c in T["classes"].items():
        src = open(os.path.join(root, c["module"]), encoding="utf-8-sig", errors="replace").read()
        tree = ast.parse(src)
        node = next((n for n in ast.walk(tree) if isinstance(n, ast.ClassDef) and n.name == c["name"] and n.lineno <= c["start"] + 50 and n.end_lineno == c["end"]), None)
        if node is None:
            continue
        bases = [ast.unparse(b) for b in node.bases]
        fields, abstract, db_table, proxy = [], False, None, False
        for b in node.body:
            if isinstance(b, ast.Assign) and isinstance(b.value, ast.Call) and len(b.targets) == 1 and isinstance(b.targets[0], ast.Name):
                fn = b.value.func; ftype = fn.attr if isinstance(fn, ast.Attribute) else fn.id if isinstance(fn, ast.Name) else None
                if ftype and (ftype.endswith("Field") or ftype in REL):
                    target = None
                    if ftype in REL and b.value.args:
                        a = b.value.args[0]; target = a.value if isinstance(a, ast.Constant) else ast.unparse(a)
                    kw = {k.arg: ast.unparse(k.value) for k in b.value.keywords if k.arg in ("choices", "default", "null", "through", "on_delete")}
                    ns = fn.value.id if isinstance(fn, ast.Attribute) and isinstance(fn.value, ast.Name) else None
                    fields.append({"name": b.targets[0].id, "type": ftype, "target": target, **kw, **({"ns": ns} if ns else {})})
            if isinstance(b, ast.ClassDef) and b.name == "Meta":
                for m in b.body:
                    if isinstance(m, ast.Assign) and any(getattr(t, "id", "") == "db_table" for t in m.targets) and isinstance(m.value, ast.Constant):
                        db_table = m.value.value
                abstract = any(isinstance(m, ast.Assign) and any(getattr(t, "id", "") == "abstract" for t in m.targets) and getattr(m.value, "value", False) is True for m in b.body)
                proxy = any(isinstance(m, ast.Assign) and any(getattr(t, "id", "") == "proxy" for t in m.targets) and getattr(m.value, "value", False) is True for m in b.body)
        info[cid] = {"name": c["name"], "module": c["module"], "bases": bases, "fields": fields, "abstract": abstract,
                     "db_table": db_table, "doc": c["doc"][:120], **({"proxy": True} if proxy else {})}
    roots = {"models.Model", "Model", "AbstractBaseUser", "AbstractUser"}
    is_model = {cid for cid, i in info.items() if any(b in roots or b.split(".")[-1] in roots for b in i["bases"])}

    def orm_field(f):
        return f.get("ns") == "models" or (f["type"] in REL and f.get("ns") in (None, "models"))
    declares = {cid for cid, i in info.items() if any(orm_field(f) for f in i["fields"])}
    changed = True
    while changed:
        names = {info[c]["name"] for c in declares | is_model}
        new = {cid for cid, i in info.items() if cid not in declares and any(b.split(".")[-1] in names for b in i["bases"])}
        changed = bool(new); declares |= new
    is_model |= declares
    is_model |= {cid for cid, i in info.items() if i.get("proxy")}
    changed = True
    while changed:
        names = {info[c]["name"] for c in is_model}
        new = {cid for cid, i in info.items() if cid not in is_model and any(b.split(".")[-1] in names for b in i["bases"])}
        changed = bool(new); is_model |= new
    for i in info.values():
        for f in i["fields"]:
            f.pop("ns", None)
    cat = {cid: info[cid] for cid in sorted(is_model)}
    json.dump(cat, open(os.path.join(out, "models.json"), "w", encoding="utf-8"), indent=0)
    aum = _auth_user_model(root)
    own = {i["name"] for i in cat.values()}
    need = {b.split(".")[-1] for i in cat.values() for b in i["bases"]} & set(AUTH_BUILTIN)
    if aum in (None, "auth.User"):
        need.add("User")
    need -= own
    changed = True
    while changed:
        new = {b for n in need for b in AUTH_BUILTIN[n][1] if b in AUTH_BUILTIN} - need - own
        changed = bool(new); need |= new
    builtin = {f"django.contrib.auth#{n}": {"name": n, "module": AUTH_BUILTIN[n][0], "bases": AUTH_BUILTIN[n][1],
                                            "fields": [{"name": a, "type": t, "target": g} for a, t, g in AUTH_BUILTIN[n][3]],
                                            "abstract": AUTH_BUILTIN[n][2], "builtin": True} for n in sorted(need)}
    json.dump({"auth_user_model": aum, "models": builtin}, open(os.path.join(out, "models_builtin.json"), "w", encoding="utf-8"), indent=0)
    return {"models": len(cat), "abstract": sum(1 for c in cat.values() if c["abstract"]), "django_auth_models": sorted(need)}


def _unused_models(out, cat):
    """Concrete models that no code outside their own model file queries (schema.json) or names in a framework
    attribute (framework_links.json). Empty when those maps are not there."""
    sp, fp = os.path.join(out, "schema.json"), os.path.join(out, "framework_links.json")
    if not (os.path.exists(sp) and os.path.exists(fp)):
        return set()
    S = json.load(open(sp, encoding="utf-8")); FL = json.load(open(fp, encoding="utf-8"))
    used = {e["to"] for e in FL["edges"] if e.get("rule") == "R1"}
    channels = {}
    for f in S.get("facts", []):
        channels.setdefault(f["channel"], set()).add(f["symbol"]["qualifiedName"].split("#")[0])
    for cid, m in cat.items():
        keys = [m["db_table"]] if m.get("db_table") else []
        keys += [m["name"] + ".objects", m["name"]]
        if any(ch in channels and channels[ch] - {m["module"]} for ch in keys):
            used.add(cid)
    return {cid for cid, m in cat.items() if not m.get("abstract") and cid not in used}


def catalog_text(out):
    """map/models_catalog.txt: one line per model, `Name [file] (bases) [abstract] [proxy] [unused]: field:type->target, ...`.
    [unused]: no view, serializer or query outside the model file uses it (only when the call maps exist)."""
    cat = json.load(open(os.path.join(out, "models.json"), encoding="utf-8"))
    bp = os.path.join(out, "models_builtin.json")
    builtin = json.load(open(bp, encoding="utf-8"))["models"] if os.path.exists(bp) else {}
    unused = {cat[c]["name"] + "|" + cat[c]["module"] for c in _unused_models(out, cat)}

    def line(m):
        flags = (" [abstract]" if m.get("abstract") else "") + (" [proxy]" if m.get("proxy") else "")
        flags += " [unused]" if f"{m['name']}|{m['module']}" in unused else ""
        fields = ", ".join(f"{f['name']}:{f['type']}" + (f"->{f['target']}" if f.get("target") else "") for f in m["fields"])
        return f"{m['name']} [{m['module']}] ({', '.join(m['bases'])}){flags}: {fields}"
    lines = [line(m) for m in sorted(cat.values(), key=lambda m: m["name"])] + [line(m) for m in builtin.values()]
    open(os.path.join(out, "models_catalog.txt"), "w", encoding="utf-8").write("\n".join(lines) + "\n")
    return {"lines": len(lines)}


# --------------------------------------------------------------------------------------------------------------------
# pythograph: call graph, routes and ORM use
# --------------------------------------------------------------------------------------------------------------------
def run_pythograph(root, out, revision):
    stamp = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.000Z")
    cmds = {
        "routes.json": ["routes", "--role", "server", "--project", str(root), "--generated-at", stamp],
        "schema.json": ["schema", "--project", str(root), "--generated-at", stamp],
        "graph.json": ["graph", "--project", str(root), "--revision", revision, "--generated-at", stamp],
    }
    sizes = {}
    for fname, args in cmds.items():
        # PYTHONIOENCODING: on Windows the child would write its stdout in the locale code page (cp1252), and any
        # non-ASCII character in the output would fail the utf-8 decoding here
        r = subprocess.run([sys.executable, "-m", "pythograph", *args], capture_output=True, text=True, encoding="utf-8",
                           env={**os.environ, "PYTHONIOENCODING": "utf-8"})
        if r.returncode != 0:
            raise RuntimeError(f"pythograph {args[0]} failed ({r.returncode}): {r.stderr.strip()[-800:]}")
        open(os.path.join(out, fname), "w", encoding="utf-8").write(r.stdout)
        sizes[fname] = len(r.stdout)
    return sizes


def map_repository(backend_root, out, revision):
    """Build every file of map/. Returns a summary with timings."""
    os.makedirs(out, exist_ok=True)
    t0 = time.time(); summary = {}
    summary["tree"] = build_tree(backend_root, out)
    summary["framework_links"] = framework_links(backend_root, out)
    summary["models"] = models_catalog(backend_root, out)
    summary["pythograph"] = run_pythograph(backend_root, out, revision)
    summary["catalog_text"] = catalog_text(out)
    summary["seconds"] = round(time.time() - t0, 1)
    return summary
