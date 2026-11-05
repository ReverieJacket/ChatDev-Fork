"""Support code of the retrieval tools (functions/function_calling/retrieval_tools.py).

Paths come from the ChatDev context (graph_directory, vars):
- read-only views of the map (<session>/retrieval/map) and of the clone (<session>/retrieval/repo/<REF_BACKEND_ROOT>);
- output ceiling of 8,000 tokens per call;
- cap of 20 exploration calls per scenario, counted in work/counters/;
- one log line per call in work/tool_log.jsonl;
- checks of save_evidence and save_guide.
"""
import datetime
import json
import os
import re

from functions.edge_processor._retrieval_pipeline import Paths, dump_json, feature_of, load_json, read, write
from functions.edge_processor._retrieval_prompts import EVIDENCE_PARTS, ID_RE, parse_requirements, section

CAP = 20
L = 8000
MAX_REFUSALS = 3
MARKERS = ("[covered]", "[not covered]", "[not verified]")
SECTION_TITLES = ["Feature objective and coverage", "Libraries and their roles", "Structural pattern",
                  "Core components", "Call flow", "Implementation steps", "Differences and pitfalls"]


def ntok(s):
    return len(s) // 4


# --------------------------------------------------------------------------------------------------------------------
# Session: paths and map (cached per map folder)
# --------------------------------------------------------------------------------------------------------------------
_CACHE = {}


class Session:
    def __init__(self, ctx):
        self.P = Paths(ctx)
        self.root = str(self.P.backend())
        key = str(self.P.map)
        if key not in _CACHE:
            M = lambda f: json.load(open(os.path.join(key, f), encoding="utf-8"))
            G = M("graph.json")
            _CACHE[key] = {"T": M("tree.json"), "G": G, "R": M("routes.json"), "S": M("schema.json"),
                           "MD": M("modules.json"), "FL": M("framework_links.json"),
                           "NODES": {n["id"]: n for n in G["nodes"]},
                           "CATALOG": open(os.path.join(key, "models_catalog.txt"), encoding="utf-8").read().splitlines()}
        self.m = _CACHE[key]
        self.T, self.G, self.R, self.S, self.MD, self.FL = (self.m[k] for k in ("T", "G", "R", "S", "MD", "FL"))

    # files of the clone
    def src(self, path):
        return open(os.path.join(self.root, path), encoding="utf-8", errors="replace").read()

    def numbered(self, path, a=1, b=10 ** 9):
        return "".join(f"{i:>5} {l}" for i, l in enumerate(self.src(path).splitlines(True)[a - 1:b], a))

    def norm(self, p):
        p = p.replace("\\", "/")
        return os.path.relpath(p, self.root).replace(os.sep, "/") if os.path.isabs(p) else p


# --------------------------------------------------------------------------------------------------------------------
# Output ceiling
# --------------------------------------------------------------------------------------------------------------------
def cap_list(text, what="lines"):
    if ntok(text) <= L:
        return text
    lines = text.splitlines(); out = []; size = 0
    for i, ln in enumerate(lines):
        if (size + len(ln) + 1) // 4 > L - 100:
            out.append(f"[... {len(lines) - i} more {what} omitted (output above 8000 tokens); refine the filter or the query]")
            break
        out.append(ln); size += len(ln) + 1
    return "\n".join(out)


# --------------------------------------------------------------------------------------------------------------------
# Exploration tools (bodies)
# --------------------------------------------------------------------------------------------------------------------
def list_repository_structure(s, path=None):
    pre = s.norm(path) if path else ""
    files = sorted([m["path"] for m in s.T["modules"].values()] + [o["path"] for o in s.T["other_files"]])
    return cap_list("\n".join(f for f in files if f.startswith(pre)), "files")


def search_keyword_include_code(s, keyword_or_code, query_intent=None):
    q = keyword_or_code.lower(); blocks, counts = [], []
    if query_intent:
        blocks.append(f"# Search intent: {query_intent}\n# Keywords: {keyword_or_code}\n")
    for path in [m["path"] for m in s.T["modules"].values()] + [o["path"] for o in s.T["other_files"]]:
        hits = [f">>> {i}: {l.strip()}" for i, l in enumerate(s.src(path).splitlines(), 1) if q in l.lower()][:50]
        if hits:
            blocks.append(f"## {path}\n" + "\n".join(hits)); counts.append((path, len(hits)))
    res = "\n".join(blocks)
    if ntok(res) > 5000:
        res = "Multiple files contain the keyword; select a file to view:\n" + "\n".join(f"{p}: {n} matching lines" for p, n in sorted(counts, key=lambda x: -x[1]))
    return cap_list(res or "No matches.")


def _skeleton(s, path):
    m = next(x for x in s.T["modules"].values() if x["path"] == path)
    out = [f"# {path} ({m['lines']} lines) — reduced by AST (file above 8000 tokens)"] + m["imports"]
    for cid in m["classes"]:
        c = s.T["classes"][cid]; out += c["decorators"] + [f"{c['header']}   # l. {c['start']}-{c['end']}"] + ["    " + a["text"] for a in c["attributes"]]
        for fid in c["methods"]:
            f = s.T["functions"][fid]; out += ["    " + d for d in f["decorators"]] + [f"    {f['header']} ...   # l. {f['start']}-{f['end']}"]
    for fid in m["functions"]:
        f = s.T["functions"][fid]; out += f["decorators"] + [f"{f['header']} ...   # l. {f['start']}-{f['end']}"]
    return "\n".join(out)


def view_file_content(s, file_path, query_intent=None):
    p = s.norm(file_path); text = s.src(p)
    if not p.endswith(".py"):
        out = text if ntok(text) <= L else text[: L * 4] + "\n[... truncated]"
    else:
        out = s.numbered(p) if ntok(text) <= L else _skeleton(s, p)
    return cap_list(out)


def _neighborhood(s, symbol_id, cap=20):
    pre = symbol_id + "."
    uses, used = {}, {}
    for e in s.G["edges"]:
        if e["from"] == symbol_id or e["from"].startswith(pre): uses.setdefault(e["to"], "call")
        if e["to"] == symbol_id or e["to"].startswith(pre): used.setdefault(e["from"], "call")
    for e in s.FL["edges"]:
        if e["from"] == symbol_id or e["from"].startswith(pre): uses.setdefault(e["to"], e["kind"])
        if e["to"] == symbol_id or e["to"].startswith(pre): used.setdefault(e["from"], e["kind"])
    for d in (uses, used):
        for k in [k for k in d if k == symbol_id or k.startswith(pre)]:
            d.pop(k)

    def fmt(d):
        items = sorted(d.items())
        out = [f"  {k}  [{v}]" for k, v in items[:cap]]
        if len(items) > cap:
            out.append(f"  ... {len(items) - cap} more (use find_dependencies/find_references)")
        return "\n".join(out) or "  (none in the map)"
    return f"\n--- USES (calls, framework links, references) ---\n{fmt(uses)}\n--- USED BY ---\n{fmt(used)}"


def _class_skeleton(s, cid):
    c = s.T["classes"][cid]
    out = c["decorators"] + [f"{c['header']}   # l. {c['start']}-{c['end']}"] + ["    " + a["text"] for a in c["attributes"]]
    for fid in c["methods"]:
        f = s.T["functions"][fid]
        out += ["    " + d for d in f["decorators"]] + [f"    {f['header']} ...   # l. {f['start']}-{f['end']}"]
    return "\n".join(out)


def view_class_details(s, class_id):
    c = s.T["classes"][class_id]
    out = s.numbered(c["module"], c["start"], c["end"]) + _neighborhood(s, class_id)
    if ntok(out) > L:
        out = f"# reduced by AST (class above 8000 tokens)\n{_class_skeleton(s, class_id)}" + _neighborhood(s, class_id)
    return out


def view_function_details(s, function_id):
    f = s.T["functions"][function_id]
    out = s.numbered(f["module"], f["start"], f["end"]) + _neighborhood(s, function_id)
    if ntok(out) > L:
        nb = _neighborhood(s, function_id)
        body = (s.numbered(f["module"], f["start"], f["end"]) + nb)[: (L * 4) - len(nb) - 200]
        out = body + "\n[... truncated: function body above 8000 tokens]" + nb
    return out


def _label(e):
    return f"[{e['kind']}]" if "kind" in e else f"[call, {e['evidence']}]"


def find_references(s, symbol_id):
    out = []
    for e in s.G["edges"]:
        if e["to"] == symbol_id or e["to"].startswith(symbol_id + "."): out.append(f"{e['from']}  {_label(e)}")
    calls = {(e["from"], e["to"]) for e in s.G["edges"]}
    for e in s.FL["edges"]:
        if (e["to"] == symbol_id or e["to"].startswith(symbol_id + ".")) and (e["from"], e["to"]) not in calls:
            out.append(f"{e['from']}  {_label(e)} l.{e['line']}")
    return cap_list("\n".join(sorted(set(out))) or "No references found in the map. Try search_keyword_include_code with the symbol name.")


def find_dependencies(s, symbol_id):
    calls = {(e["from"], e["to"]) for e in s.G["edges"]}
    out = [f"{e['to']}  {_label(e)}" for e in s.G["edges"] if e["from"] == symbol_id or e["from"].startswith(symbol_id + ".")]
    out += [f"{e['to']}  {_label(e)} l.{e['line']}" for e in s.FL["edges"] if (e["from"] == symbol_id or e["from"].startswith(symbol_id + ".")) and (e["from"], e["to"]) not in calls]
    res = "\n".join(sorted(set(out)))
    mod = symbol_id.split("#")[0][:-3].replace("/", ".").removesuffix(".__init__")
    imps = sorted(b for a, b in s.MD["edges"] if a == mod)
    if imps:
        res += "\nMODULE IMPORTS (project):\n" + "\n".join(imps)
    n = s.m["NODES"].get(symbol_id)
    if n and n.get("unresolvedCalls", {}).get("direct"):
        res += f"\nNOTE: {n['unresolvedCalls']['direct']} call(s) in this symbol could not be resolved statically ({', '.join(n.get('unresolvedReasons', {}))}). Use search_keyword_include_code or view_function_details to inspect them."
    return cap_list(res or "No dependencies found in the map.")


def list_routes(s, pattern):
    q = pattern.lower()
    return cap_list("\n".join(f"{f['method']:6} {f['channel']}  ->  {f['symbol']['qualifiedName']}" for f in s.R["facts"]
                              if q in f["channel"].lower() or q in f["symbol"]["qualifiedName"].lower()) or "No routes.", "routes")


def orm_usage(s, symbol_prefix=None, table=None):
    out = set()
    for f in s.S["facts"]:
        q = f["symbol"]["qualifiedName"]
        if f["channel"] in ("*",) or (symbol_prefix and not q.startswith(symbol_prefix)) or (table and table.lower() not in f["channel"].lower()):
            continue
        out.add(f"{q}  uses  {f['channel']}")
    return cap_list("\n".join(sorted(out)) or "No ORM usage found.")


def list_models(s, text=None):
    return cap_list("\n".join(l for l in s.m["CATALOG"] if not text or text.lower() in l.lower()) or "No models match.", "models")


def not_found(s, symbol):
    msg = f"NOT FOUND: '{symbol}' is not defined in the map."
    if "#" in symbol and "." in symbol.split("#")[1]:
        cls_id = symbol.rsplit(".", 1)[0]; meth = symbol.rsplit(".", 1)[1]
        if cls_id in s.T["classes"]:
            c = s.T["classes"][cls_id]
            msg += f" The class exists ({c['header']}) but does not define '{meth}': it is probably inherited from a base class. Defined methods: " + ", ".join(m.split(".")[-1] for m in c["methods"])
    name = symbol.split("#")[-1].split(".")[-1].lower()
    sims = [k for k in list(s.T["classes"]) + list(s.T["functions"]) if k.split("#")[-1].split(".")[-1].lower() == name][:8]
    if sims:
        msg += "\nSymbols with this name: " + ", ".join(sims)
    return msg


EXPLORATION = {f.__name__: f for f in (list_models, list_repository_structure, search_keyword_include_code, view_file_content,
                                       view_class_details, view_function_details, find_references, find_dependencies,
                                       list_routes, orm_usage)}


# --------------------------------------------------------------------------------------------------------------------
# Counters, flags, log
# --------------------------------------------------------------------------------------------------------------------
def counter(P, scenario):
    return load_json(P.w("counters", f"{scenario}.json"), {"calls": 0, "evidence_refusals": 0})


def save_counter(P, scenario, c):
    dump_json(P.w("counters", f"{scenario}.json"), c)


def no_coverage_flag(P, feature):
    return P.w("no_coverage", f"{feature}.flag").exists()


def log_call(P, name, scenario, counted, args, out):
    with open(P.w("tool_log.jsonl"), "a", encoding="utf-8") as fh:
        fh.write(json.dumps({"t": datetime.datetime.now().isoformat(timespec="seconds"), "tool": name, "scenario": scenario,
                             "counted": counted, "args": {k: v for k, v in args.items() if k not in ("content", "entities")},
                             "result_tokens": ntok(out)}, ensure_ascii=False) + "\n")


def run_exploration(name, ctx, scenario, **args):
    """Runs one exploration tool with the cap, the no-coverage answer, the error messages and the log."""
    s = Session(ctx); P = s.P; counted = False
    try:
        if not scenario:
            out = "ERROR: argument 'scenario' is required (the scenario id, RFxx.n)."
        elif no_coverage_flag(P, feature_of(scenario)):
            out = (f"Feature {feature_of(scenario)} is confirmed as having no reference coverage. Do not explore: save a minimal "
                   "evidence with save_evidence, with every Traceability step marked [not covered].")
        else:
            c = counter(P, scenario)
            if c["calls"] >= CAP:
                out = f"LIMIT REACHED: {CAP} exploration calls for {scenario}. Save the evidence now with save_evidence."
            else:
                c["calls"] += 1; save_counter(P, scenario, c); counted = True
                out = EXPLORATION[name](s, **args)
    except KeyError as e:
        out = not_found(s, str(e).strip("'"))
    except TypeError as e:
        out = f"ERROR: bad arguments for {name}: {e}"
    except Exception as e:
        out = f"ERROR: {type(e).__name__}: {e}"
    log_call(P, name, scenario, counted, {"scenario": scenario, **{k: v for k, v in args.items() if v is not None}}, out)
    return out


def run_logged(name, ctx, fn, **args):
    P = Paths(ctx)
    try:
        out = fn(P, **args)
    except Exception as e:
        out = f"ERROR: {type(e).__name__}: {e}"
    log_call(P, name, args.get("scenario"), False, args, out)
    return out


# --------------------------------------------------------------------------------------------------------------------
# Evidence tools
# --------------------------------------------------------------------------------------------------------------------
def _scenario_info(P, scenario):
    data = load_json(P.w("features.json"), {"features": []})
    for f in data["features"]:
        for sc in f["scenarios"]:
            if sc["id"] == scenario:
                return f, sc
    return None, None


def read_evidence(P, scenario, other_scenario=None):
    feat = feature_of(scenario)
    d = P.w("evidence", "x").parent
    files = sorted(f for f in os.listdir(d) if f.startswith(feat + ".") and f != f"{scenario}.md") if d.is_dir() else []
    if other_scenario:
        p = d / f"{other_scenario}.md"
        if feature_of(other_scenario) != feat or not p.exists():
            return f"No saved evidence for {other_scenario} in feature {feat}. Saved: {', '.join(x[:-3] for x in files) or 'none'}."
        return cap_list(read(p))
    if not files:
        return f"No evidence saved yet for other scenarios of {feat}."
    out = []
    for fn in files:
        t = read(d / fn)
        tr = section(t, "Traceability", EVIDENCE_PARTS) or ""
        comps = sorted(set(ID_RE.findall(section(t, "Components", EVIDENCE_PARTS) or "")))
        out.append(f"## {fn[:-3]}\nTraceability:\n{tr.strip()}\nComponents: {', '.join(comps) or '(none)'}")
    return cap_list("\n\n".join(out) + "\n\nCall read_evidence with other_scenario to read one in full.")


def _opened(P):
    ids, files = set(), set()
    p = P.w("tool_log.jsonl")
    if p.exists():
        for l in open(p, encoding="utf-8"):
            try:
                d = json.loads(l)
            except Exception:
                continue
            a = d.get("args", {})
            if d.get("tool") == "view_class_details" and a.get("class_id"): ids.add(a["class_id"])
            elif d.get("tool") == "view_function_details" and a.get("function_id"): ids.add(a["function_id"])
            elif d.get("tool") == "view_file_content" and a.get("file_path"): files.add(a["file_path"].lstrip("./"))
    return ids, files


def _rule_names(s):
    perms = {c["name"] for c in s.T["classes"].values() if re.search(r"\(\s*[\w.]*Permission\b", c.get("header", ""))}
    decos = set()
    for fn in s.T["functions"].values():
        for dd in fn.get("decorators", []):
            m = re.match(r"@\s*([\w.]+)", dd)
            if m: decos.add(m.group(1).split(".")[-1])
    for c in s.T["classes"].values():
        for dd in c.get("decorators", []):
            m = re.match(r"@\s*([\w.]+)", dd)
            if m: decos.add(m.group(1).split(".")[-1])
    names = {n for n in perms | decos if not n.startswith("_")}
    by_name = {}
    for cid, c in s.T["classes"].items():
        if c["name"] in names: by_name.setdefault(c["name"], set()).add(cid)
    for fid, fn in s.T["functions"].items():
        if fn["name"] in names and not fn.get("class"): by_name.setdefault(fn["name"], set()).add(fid)
    return by_name


def _unread_citations(s, covered_lines):
    ids, files = _opened(s.P)

    def is_open(cid):
        p, q = cid.split("#", 1)
        return cid in ids or f"{p}#{q.split('.')[0]}" in ids or p in files
    rn = _rule_names(s); out = []
    for ln in covered_lines:
        for cid in ID_RE.findall(ln):
            if not is_open(cid) and cid not in out: out.append(cid)
        bare = ID_RE.sub("", ln)
        for name, defs in rn.items():
            if re.search(r"\b" + re.escape(name) + r"\b", bare) and not any(is_open(d) for d in defs) and name not in out:
                out.append(name)
    return out


def _check_evidence(s, scenario, text, feat_flagged):
    _, sc = _scenario_info(s.P, scenario)
    errs = []
    for part in EVIDENCE_PARTS:
        if not re.search(r"^#{1,6}\s*(\d+\.\s*)?" + re.escape(part) + r"\b", text, re.M | re.I):
            errs.append(f"missing part '{part}' (use a markdown heading)")
    tr = section(text, "Traceability", EVIDENCE_PARTS) or ""
    lines = [ln.strip() for ln in tr.splitlines() if ln.strip().startswith(("-", "*"))]
    if sc and len(lines) != sc["steps"]:
        errs.append(f"Traceability must have exactly one bullet line per Gherkin step: the scenario has {sc['steps']} steps, found {len(lines)}")
    for ln in lines:
        mk = [m for m in MARKERS if ln.endswith(m)]
        if not mk:
            errs.append(f"traceability line must end with [covered], [not covered] or [not verified]: '{ln[:80]}'")
            continue
        if mk[0] == "[covered]":
            if not ID_RE.search(ln) or not re.search(r"call\s*#?\s*\d+", ln, re.I):
                errs.append(f"a [covered] line must cite a component id (path#Name) and the call number that showed it: '{ln[:80]}'")
        if mk[0] == "[not covered]" and not re.search(r"call\s*#?\s*\d+", ln, re.I):
            errs.append(f"a [not covered] line must cite the call(s) that searched for the behavior ('call N'): '{ln[:80]}'")
    unread = _unread_citations(s, [ln for ln in lines if ln.endswith("[covered]")])
    if unread:
        errs.append("these components are cited on [covered] lines but were never opened with view_class_details, view_function_details "
                    "or view_file_content in this run; open them, or do not cite them as the source of the behavior: " + ", ".join(unread[:12]))
    covered = [ln for ln in lines if ln.endswith("[covered]")]
    comps = ID_RE.findall(section(text, "Components", EVIDENCE_PARTS) or "")
    if covered and not comps:
        errs.append("Components must list the confirmed components with id (path#Name)")
    if feat_flagged and covered:
        errs.append("this feature is confirmed as having no reference coverage: mark every step [not covered]")
    return errs, lines


def save_evidence(ctx, scenario, content):
    s = Session(ctx); P = s.P
    feat = feature_of(scenario)
    flagged = no_coverage_flag(P, feat)
    errs, lines = _check_evidence(s, scenario, content, flagged)
    c = counter(P, scenario)
    if errs and c["evidence_refusals"] < MAX_REFUSALS:
        c["evidence_refusals"] += 1; save_counter(P, scenario, c)
        return "REFUSED (attempt %d of %d). Fix and call save_evidence again:\n- " % (c["evidence_refusals"], MAX_REFUSALS) + "\n- ".join(errs)
    d = P.w("evidence", "x").parent
    first = not any(f.startswith(feat + ".") for f in os.listdir(d)) if d.is_dir() else True
    text = content
    if errs:
        text = "<!-- OUT OF STANDARD: " + "; ".join(errs)[:500] + " -->\n" + text
    write(P.w("evidence", f"{scenario}.md"), text)
    msg = f"evidence saved for {scenario}" + (" (out of standard)" if errs else "")
    if first and lines and all(ln.endswith("[not covered]") for ln in lines):
        mp = load_json(P.w("concepts", f"{feat}.json"), {"entities": []})
        # concepts saved out of standard (after refusals) do not count as confirmation of no coverage
        confs = ["out of standard"] if mp.get("out_of_standard") else None
        confs = confs or [cd.get("confidence", "") for e in mp.get("entities", []) for cd in e.get("candidates", [])] or ["no match"]
        if all(cf in ("low", "no match") for cf in confs):
            write(P.w("no_coverage", f"{feat}.flag"), f"confirmed by {scenario}\n")
            msg += f"; feature {feat} confirmed as having no reference coverage"
    return msg


# --------------------------------------------------------------------------------------------------------------------
# Guide tool
# --------------------------------------------------------------------------------------------------------------------
FRAMEWORK = {"Meta", "Model", "ModelSerializer", "Serializer", "APIView", "ViewSet", "ModelViewSet", "GenericViewSet",
             "BasePermission", "TextChoices", "IntegerChoices", "Enum", "IntEnum", "AbstractBaseUser", "AbstractUser",
             "PermissionsMixin", "BaseUserManager", "AppConfig"}


def _check_guide(s, item, text):
    P = s.P; errs = []; pos = []
    for i, t in enumerate(SECTION_TITLES, 1):
        m = re.search(r"^#{1,6}\s*(\d+\.\s*)?" + re.escape(t) + r"\s*$", text, re.M | re.I)
        if not m:
            errs.append(f"missing section '{i}. {t}' (markdown heading with this exact title)")
        else:
            pos.append(m.start())
    if len(pos) == 7 and pos != sorted(pos):
        errs.append("the 7 sections must be in the order 1 to 7")
    gtext = read(P.w("glossary.md")) if P.w("glossary.md").exists() else ""
    gloss = {m.lower() for m in re.findall(r"`([A-Z][A-Za-z0-9]+)`", gtext)}
    refs = {c["name"] for c in s.T["classes"].values()}
    for name in re.findall(r"^\s*class\s+(\w+)", "\n".join(re.findall(r"```(?:python)?\n(.*?)```", text, re.S)), re.M):
        if name in FRAMEWORK or name in refs:
            continue
        if not any(gn in name.lower() for gn in gloss):
            errs.append(f"class name '{name}' does not use a glossary identifier (nor is it a reference or framework name)")
    discard = ""
    m = re.search(r"Components outside the guide:(.*)", text)
    if m:
        discard = m.group(1)
    body = text.replace(discard, "") if discard else text
    shared_txt = read(P.g("SHARED.md")) if P.g("SHARED.md").exists() else ""
    inv = load_json(P.w("inventory.json"), {}); cov = load_json(P.w("coverage.json"), {})
    if item == "SHARED":
        names = sorted({x.split("#")[1].split(".")[0] for x in inv.get("shared", [])})
        missing = [n for n in names if n not in body and n not in discard]
        if missing:
            errs.append("shared components neither described nor discarded with a reason: " + ", ".join(missing))
        return errs
    flagged = no_coverage_flag(P, item)
    s1 = section(text, SECTION_TITLES[0], SECTION_TITLES) or ""
    expected = {k: v for k, v in cov.get("scenarios", {}).items() if feature_of(k) == item}
    if flagged:
        if "no reference coverage" not in s1.lower():
            errs.append("this feature has no reference coverage: section 1 must state 'no reference coverage'")
        return errs
    for sid, label in expected.items():
        m = re.search(r"^\s*[-*]\s*" + re.escape(sid) + r"\b[^:\n]*:\s*(covered|partial|not covered)\b", s1, re.M | re.I)
        if not m:
            errs.append(f"section 1 must have a line '- {sid} <scenario name>: {label} ...'")
        elif m.group(1).lower() != label:
            errs.append(f"coverage of {sid} must be '{label}' (computed from the evidence), found '{m.group(1)}'")
    feat_inv = inv.get("features", {}).get(item, {})
    shared = set(inv.get("shared", []))
    for cid in feat_inv.get("components", []):
        q = cid.split("#")[1]; n = q.split(".")[0]
        s45 = (section(text, SECTION_TITLES[3], SECTION_TITLES) or "") + (section(text, SECTION_TITLES[4], SECTION_TITLES) or "")
        if cid in shared and (n in shared_txt or q in shared_txt):
            continue
        if cid in feat_inv.get("covered", []):
            if n in s45 or q in s45:
                continue
            errs.append(f"component '{n}' supports a [covered] step: describe it in section 4 or 5 (a mention only in another section is not enough)")
            continue
        if n in body or q in body:
            continue
        if n not in discard:
            errs.append(f"inventory component '{n}' is neither in the guide nor in 'Components outside the guide: {n} (reason)'")
    return list(dict.fromkeys(errs))


def save_guide(ctx, item, content):
    s = Session(ctx); P = s.P
    st = load_json(P.w("guide_refusals.json"), {})
    errs = _check_guide(s, item, content)
    if errs and st.get(item, 0) < MAX_REFUSALS:
        st[item] = st.get(item, 0) + 1; dump_json(P.w("guide_refusals.json"), st)
        return "REFUSED (attempt %d of %d). Fix and call save_guide again:\n- " % (st[item], MAX_REFUSALS) + "\n- ".join(errs)
    text = content
    if errs:
        text = "<!-- OUT OF STANDARD: " + "; ".join(errs)[:500] + " -->\n" + text
    write(P.g(f"{item}.md"), text)
    return f"guide saved for {item} ({ntok(text)} tokens approx.)" + (" (out of standard)" if errs else "")


# --------------------------------------------------------------------------------------------------------------------
# Glossary, profiles and concepts: saved by tool, with checks and up to 3 refusals, so that the model can fix a refused
# reply inside its own node
# --------------------------------------------------------------------------------------------------------------------
GLOSS_LINE = re.compile(r"^\s*[-*]\s*(.+?)\s*→\s*`([^`]+)`\s*:\s*\S")
CONFIDENCES = ("high", "medium", "low", "no match")


def _norm_name(x):
    return re.sub(r"[\s_\-]", "", str(x)).lower()


def _glossary_ids(P):
    t = read(P.w("glossary.md")) if P.w("glossary.md").exists() else ""
    return [m.group(2) for m in (GLOSS_LINE.match(l) for l in t.splitlines()) if m]


def _refusals(P, key):
    return load_json(P.w("save_refusals.json"), {}).get(key, 0)


def _refuse(P, key, tool, errs):
    st = load_json(P.w("save_refusals.json"), {}); st[key] = st.get(key, 0) + 1; dump_json(P.w("save_refusals.json"), st)
    return f"REFUSED (attempt {st[key]} of {MAX_REFUSALS}). Fix and call {tool} again:\n- " + "\n- ".join(errs)


def _log_out_of_standard(P, what, errs):
    with open(P.w("errors.log"), "a", encoding="utf-8") as fh:
        fh.write(f"[{datetime.datetime.now().isoformat(timespec='seconds')}] {what} saved OUT OF STANDARD after "
                 f"{MAX_REFUSALS} refusals: " + "; ".join(errs)[:1500] + "\n")


def _expected_feature(P, folder):
    """The feature of the running map instance: the first feature, in the order of the requirements, without a saved file
    in `folder`. Valid because each map runs one instance at a time, in order (max_parallel: 1)."""
    for f in load_json(P.w("features.json"), {"features": []})["features"]:
        if not P.w(folder, f"{f['id']}.json").exists():
            return f["id"]
    return None


def save_glossary(P, content):
    errs, ids, seen = [], [], set()
    lines = [l for l in (content or "").splitlines() if l.strip()]
    for l in lines:
        if l.lstrip().startswith(("-", "*")):
            m = GLOSS_LINE.match(l)
            if not m:
                errs.append(f"entry not in the format '- <requirement term> → `<Identifier>`: <definition>': '{l.strip()[:100]}'")
                continue
            if m.group(2) in seen:
                errs.append(f"identifier `{m.group(2)}` is defined more than once")
            seen.add(m.group(2)); ids.append(m.group(2))
    if not ids:
        errs.append("no glossary entry found (one line per concept: '- <requirement term> → `<Identifier>`: <definition>')")
    if errs and _refusals(P, "glossary") < MAX_REFUSALS:
        return _refuse(P, "glossary", "save_glossary", errs)
    if errs:
        _log_out_of_standard(P, "glossary", errs)
    write(P.w("glossary.md"), "\n".join(lines) + "\n")
    return f"glossary saved ({len(ids)} entries)" + (" (out of standard)" if errs else "")


def save_profiles(P, feature, entities):
    expected = _expected_feature(P, "profiles")
    if expected is None:
        return "ERROR: the profiles of every feature are already saved."
    if feature != expected:
        return (f"REFUSED: this instance profiles feature {expected} (the prompt names it); you sent '{feature}'. "
                f"Call save_profiles again with feature \"{expected}\".")
    key = f"profiles:{feature}"
    gl = _glossary_ids(P); by_norm = {_norm_name(i): i for i in gl}
    errs, out, names = [], [], set()
    if not isinstance(entities, list) or not entities:
        errs.append("entities must be a non-empty list of objects {\"entity\", \"profile\", \"contains\"}")
        entities = []
    for i, e in enumerate(entities, 1):
        if not isinstance(e, dict):
            errs.append(f"item {i} is not an object"); continue
        name = e.get("entity")
        if not isinstance(name, str) or not name.strip():
            errs.append(f"item {i}: missing \"entity\""); continue
        canon = name if name in gl else by_norm.get(_norm_name(name))   # case/space-only differences are normalized
        if canon is None:
            errs.append(f"entity '{name}' is not a glossary identifier")
            canon = name
        if canon in names:
            errs.append(f"entity '{canon}' appears more than once")
        names.add(canon)
        if not isinstance(e.get("profile"), str) or not e["profile"].strip():
            errs.append(f"entity '{canon}': missing \"profile\"")
        cont = e.get("contains", [])
        if not isinstance(cont, list) or not all(isinstance(x, str) for x in cont):
            errs.append(f"entity '{canon}': \"contains\" must be a list of glossary identifiers (empty if none)"); cont = []
        ccanon = []
        for x in cont:
            cx = x if x in gl else by_norm.get(_norm_name(x))
            if cx is None:
                errs.append(f"entity '{canon}': \"contains\" names '{x}', which is not a glossary identifier"); cx = x
            ccanon.append(cx)
        out.append({"entity": canon, "profile": e.get("profile", ""), "contains": ccanon})
    if errs and gl and any("not a glossary identifier" in x for x in errs):
        errs.append("glossary identifiers: " + ", ".join(gl))
    if errs and _refusals(P, key) < MAX_REFUSALS:
        return _refuse(P, key, "save_profiles", errs)
    data = {"feature": feature, "entities": out}
    if errs:
        data["out_of_standard"] = errs; _log_out_of_standard(P, f"profiles of {feature}", errs)
    dump_json(P.w("profiles", f"{feature}.json"), data)
    return f"profiles saved for {feature} ({len(out)} entities)" + (" (out of standard)" if errs else "")


def _catalog_ids(P):
    M = load_json(P.map / "models.json", {})
    by_name = {}
    for k, v in M.items():
        by_name.setdefault(v["name"], []).append(k)
    B = load_json(P.map / "models_builtin.json", {"models": {}})["models"]
    for k, v in B.items():
        by_name.setdefault(v["name"], []).append(f"{v['module']}#{v['name']}")
    return set(M) | {f"{v['module']}#{v['name']}" for v in B.values()}, by_name


def save_concepts(P, feature, entities):
    expected = _expected_feature(P, "concepts")
    if expected is None:
        return "ERROR: the concepts of every feature are already saved."
    if feature != expected:
        return (f"REFUSED: this instance maps feature {expected} (the prompt names it); you sent '{feature}'. "
                f"Call save_concepts again with feature \"{expected}\".")
    prof = load_json(P.w("profiles", f"{feature}.json"))
    if prof is None:
        return f"ERROR: no saved profiles for {feature}."
    key = f"concepts:{feature}"
    pnames = [e["entity"] for e in prof["entities"]]; by_norm = {_norm_name(n): n for n in pnames}
    ids, by_name = _catalog_ids(P)
    errs, cands = [], {}
    if not isinstance(entities, list) or not entities:
        errs.append("entities must be a non-empty list of objects {\"entity\", \"candidates\"}"); entities = []
    for i, e in enumerate(entities, 1):
        if not isinstance(e, dict):
            errs.append(f"item {i} is not an object"); continue
        name = e.get("entity"); canon = name if name in pnames else by_norm.get(_norm_name(name or ""))
        if canon is None:
            errs.append(f"item {i}: entity '{name}' is not one of the entity profiles"); continue
        if canon in cands:
            errs.append(f"entity '{canon}' appears more than once"); continue
        cs = e.get("candidates")
        if not isinstance(cs, list) or not cs:
            errs.append(f"entity '{canon}': \"candidates\" must be a non-empty list (use model_id \"no match\" if nothing fits)"); cs = []
        fixed = []
        for j, c in enumerate(cs, 1):
            if not isinstance(c, dict):
                errs.append(f"entity '{canon}', candidate {j}: not an object"); continue
            mid, conf = c.get("model_id"), c.get("confidence")
            if conf not in CONFIDENCES:
                errs.append(f"entity '{canon}', candidate {j}: confidence must be one of {', '.join(CONFIDENCES)}")
            if not isinstance(c.get("evidence"), str) or not c["evidence"].strip():
                errs.append(f"entity '{canon}', candidate {j}: missing \"evidence\"")
            if mid == "no match":
                if conf != "no match":
                    errs.append(f"entity '{canon}': model_id \"no match\" needs confidence \"no match\"")
            elif not isinstance(mid, str) or not mid.strip():
                errs.append(f"entity '{canon}', candidate {j}: missing \"model_id\"")
            elif mid not in ids:
                nm = mid.split("#")[-1].strip()
                if len(by_name.get(nm, [])) == 1:      # right class, wrong or missing path: use the catalog id
                    mid = by_name[nm][0]
                else:
                    errs.append(f"entity '{canon}', candidate {j}: model '{c.get('model_id')}' is not in the model catalog")
            fixed.append({"model_id": mid, "evidence": c.get("evidence", ""), "mismatch": c.get("mismatch", ""), "confidence": conf})
        cands[canon] = fixed
    missing = [n for n in pnames if n not in cands]
    if missing:
        errs.append("no item for these entity profiles: " + ", ".join(missing) + " (one item per profile, with the same entity name)")
    if errs and _refusals(P, key) < MAX_REFUSALS:
        return _refuse(P, key, "save_concepts", errs)
    ents = [{"entity": e["entity"], "profile": e.get("profile", ""), "contains": e.get("contains", []),
             "candidates": cands.get(e["entity"]) or [{"model_id": "no match", "evidence": "no candidates were saved for this entity",
                                                      "mismatch": "", "confidence": "no match"}]} for e in prof["entities"]]
    data = {"feature": feature, "entities": ents}
    if errs or prof.get("out_of_standard"):
        data["out_of_standard"] = errs or ["profiles out of standard"]
        if errs:
            _log_out_of_standard(P, f"concepts of {feature}", errs)
    dump_json(P.w("concepts", f"{feature}.json"), data)
    return f"concepts saved for {feature}" + (" (out of standard)" if errs else "")
