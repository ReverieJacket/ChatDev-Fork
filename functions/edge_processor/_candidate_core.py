"""Choice of the reference repository, for the retrieval workflow (yaml_instance/retrieval_candidate.yaml).

Steps:
  A1-A3  LLM nodes (features, keywords, topics), saved by tools in candidate/intent.json
  B1-B3  GitHub search, recurrence filter (Q >= 2), stack check, order by stars -> candidate/candidates.json
  C1     clone and model catalog of the first 3 -> candidate/clones/, candidate/maps/, candidate/mapped.json
  C2-C3  LLM nodes (glossary, mapping per candidate), saved by tools
  C4     weighted coverage -> candidate/coverage.json
  D      choice -> candidate/selection.json, candidate/selection_record.md; the chosen clone goes to retrieval/repo/

Everything lives in <graph_directory>/retrieval/candidate/, apart from work/, map/, repo/ and guide/.
Clone and catalog use the same functions as _retrieval_mapping.py. Static analysis only:
the candidates are never imported or executed.
"""
import ast
import datetime
import fnmatch
import json
import math
import os
import re
import shutil
import stat
import time
from pathlib import Path

import requests

from functions.edge_processor import _retrieval_mapping as mapping
from functions.edge_processor._retrieval_prompts import parse_requirements

TOP_MAPPED = 3          # candidates mapped in step C
Q_MIN = 2               # recurrence filter of B2
MAX_CANDIDATES = 10
MAX_REFUSALS = 3


# --------------------------------------------------------------------------------------------------------------------
# Paths and files
# --------------------------------------------------------------------------------------------------------------------
class CPaths:
    """Folders of one execution: <graph_directory>/retrieval/candidate and retrieval/repo (handed to the mapping workflow)."""

    def __init__(self, ctx):
        gd = (ctx or {}).get("graph_directory")
        if not gd:
            raise RuntimeError("graph_directory missing from the ChatDev context")
        self.vars = dict((ctx or {}).get("vars") or {})
        self.root = Path(gd) / "retrieval"
        self.cand = self.root / "candidate"
        self.repo = self.root / "repo"
        self.cand.mkdir(parents=True, exist_ok=True)

    def c(self, *parts):
        p = self.cand.joinpath(*parts)
        p.parent.mkdir(parents=True, exist_ok=True)
        return p


def load_json(p, default=None):
    try:
        return json.load(open(p, encoding="utf-8"))
    except Exception:
        return default


def dump_json(p, obj):
    Path(p).parent.mkdir(parents=True, exist_ok=True)
    json.dump(obj, open(p, "w", encoding="utf-8"), indent=1, ensure_ascii=False)


def write(p, text):
    Path(p).parent.mkdir(parents=True, exist_ok=True)
    open(p, "w", encoding="utf-8").write(text)


def log_error(P, step, msg):
    with open(P.c("errors.log"), "a", encoding="utf-8") as fh:
        fh.write(f"[{datetime.datetime.now().isoformat(timespec='seconds')}] {step}: {msg}\n")


def progress(msg):
    """One line in the terminal of the ChatDev server: edge functions do not show in the web interface."""
    print(f"[candidate] {msg}", flush=True)


def slug(repo):
    return repo.replace("/", "__")


def requirement_ids(P):
    _, feats = parse_requirements(open(P.c("requirements.md"), encoding="utf-8").read())
    return [f["id"] for f in feats]


# --------------------------------------------------------------------------------------------------------------------
# Prompts. Each goes in the message, followed by its data; the node role only names the role.
A1_PROMPT = """You receive the functional requirements of a software, written in Gherkin and divided into
features (RF01, RF02, ...) and scenarios. For every feature, identified by its RF id as written
in the text, produce:
- summary: in up to two sentences, what the feature lets the user do or the value it delivers
  to the user, without the rules and conditions of the scenarios;
- weight: how difficult the feature is to implement (1 = low, 2 = medium, 3 = high), with a
  one-line justification.
Every feature must have a summary and a weight.

Save the result by calling the tool save_features(features), where features is a list of
objects {id, summary, weight, why}. Then reply only "features saved"."""

A2_PROMPT = """You receive the summaries of the features of a software.

1. description: write a short paragraph describing the typical workflow of a user in the
   application, leaving out the setup.

2. keywords: from the description, take the 5 single words that name the objects the user creates
   and works on along that workflow, not the people involved.

Save the result by calling the tool save_keywords(description, keywords), where description is
a string and keywords is a list of strings. Then reply only "keywords saved"."""

A3_PROMPT = """You receive the summaries of the features of a software and the keywords chosen to search for
it. They will be used to search GitHub for an open-source project of the same type of software.

Choose 5 GitHub topics for the type of software described by the summaries:
- 2 topics of exactly two words joined by a hyphen, that best describe the domain of the
  software, in lowercase;
- 3 single words that would likely appear in the topics of the GitHub page of a software from
  that domain, not the given keywords.
To choose them, think of well-known proprietary products of the same type of software and of the
topics an open-source alternative to them would use on GitHub. Do not include topics about
technology, deployment or licensing. Prefer topics commonly used on GitHub over rare or overly
specific ones.

Save the result by calling the tool save_topics(category_topics), where category_topics is a
list of strings. Then reply only "topics saved"."""

# --------------------------------------------------------------------------------------------------------------------
C2_PROMPT = """You define the domain concepts of the functional requirements below. For each concept
(entities, roles, statuses, relations and important value sets), give an English identifier,
a one-line definition taken from the requirements, and the ids of the features (RFxx) where it
appears. Use the requirements' own words to choose identifiers; create a name only where the
requirements give none. Use CamelCase for entities.

Save the result by calling the tool save_candidate_glossary(concepts), where concepts is a list of
objects {id, definition, features}. Then reply only "glossary saved"."""

C3_PROMPT = """You check which domain concepts of a software are present in the data models of a reference
repository (Django). You receive the glossary of concepts and the model catalog of the
repository: one line per model, with the model name, its file, its base classes and its fields;
each field shows its type and, for relations, the target model. Format of each line
([abstract] and [proxy] appear only when they apply):
Name [file] (bases) [abstract] [proxy]: field:type->target, ...
Do not match by name: the reference may use different words for the same concept and may split
or merge concepts differently from the requirements. Match by structure: a concept is covered
when a model, or a field or relation of a model, has the attributes and relations the concept
needs. For each concept of the glossary, answer covered true or false; if covered, give the
model and the fields that support it.

Save the result by calling the tool save_mapping(repo, concepts), where repo is the repository
named below and concepts is a list of objects {id, covered, model, fields}. Then reply only "mapping saved"."""


def summaries_block(intent):
    return "\n".join(f"{f['id']}: {f['summary']}" for f in intent["features"])


# --------------------------------------------------------------------------------------------------------------------
# GitHub (step B and the commit of C1). The token comes from the environment or from the .env of the ChatDev folder;
# it is never written to the YAML vars or to the logs.
# --------------------------------------------------------------------------------------------------------------------
def github_token():
    tok = os.environ.get("GITHUB_TOKEN")
    if tok:
        return tok.strip()
    for envp in (Path.cwd() / ".env", Path(__file__).resolve().parents[2] / ".env"):
        if envp.exists():
            for line in envp.read_text(encoding="utf-8", errors="replace").splitlines():
                m = re.match(r"\s*GITHUB_TOKEN\s*=\s*(.+)\s*$", line)
                if m:
                    return m.group(1).strip().strip('"').strip("'")
    raise RuntimeError("GITHUB_TOKEN not found in the environment nor in .env")


class GH:
    def __init__(self):
        self.s = requests.Session()
        self.s.headers.update({"Authorization": f"Bearer {github_token()}", "Accept": "application/vnd.github+json",
                               "X-GitHub-Api-Version": "2022-11-28"})
        self.calls = {"search": 0, "core": 0}

    def get(self, url, params=None, kind="core", raw=False):
        headers = {"Accept": "application/vnd.github.raw"} if raw else None
        r = None
        for _ in range(5):
            r = self.s.get("https://api.github.com" + url, params=params, headers=headers, timeout=60)
            self.calls[kind] += 1
            if r.status_code in (403, 429) and ("rate limit" in r.text.lower() or "secondary" in r.text.lower()):
                reset = int(r.headers.get("x-ratelimit-reset", time.time() + 60))
                time.sleep(max(5, min(120, reset - time.time() + 2)))
                continue
            return r
        return r


# --- stack check (B3) ----------------------------------------------------------
SKIP_DIRS = {"node_modules", ".venv", "venv", "vendor", ".git"}
NONPROD = {"tests", "test", "example", "examples", "docs", "doc"}
DEP_PATTERNS = ["requirements*.txt", "*.in", "pyproject.toml", "Pipfile", "setup.py", "setup.cfg",
                "poetry.lock", "uv.lock", "Pipfile.lock", "Dockerfile"]
RE_DJANGO = re.compile(r'(?im)(?<![\w.-])django(?![\w-])\s*(\[[^\]]*\])?\s*(==|>=|<=|~=|!=|>|<|=|\^|\s*$|["\',;)]|\s+[<>=~])')
RE_DRF = re.compile(r'(?i)(?<![\w-])djangorestframework(?![\w-])')
RE_PG_DEP = re.compile(r'(?i)(?<![\w-])psycopg(2)?(-binary|-pool|-c)?(?![\w])')
RE_PG_CONF = re.compile(r'(?i)(django\.db\.backends\.(postgresql|postgresql_psycopg2)|django\.contrib\.gis\.db\.backends\.postgis|django\.contrib\.postgres|postgres(ql)?://|image:\s*["\']?(postgres|postgis|[\w./-]*/postgis)[:\s"\'])')
RE_DRF_SETTINGS = re.compile(r'["\']rest_framework["\']')
RE_SETTINGS = re.compile(r'ROOT_URLCONF')
RE_SETTINGS2 = re.compile(r'INSTALLED_APPS')
RE_WSGI = re.compile(r'get_(wsgi|asgi)_application')


def _nonprod(path):
    return any(p.lower() in NONPROD for p in path.split("/")[:-1])


def _tree(gh, full, branch, info):
    r = gh.get(f"/repos/{full}/git/trees/{branch}", {"recursive": "1"})
    if r.status_code != 200:
        info["tree_error"] = r.status_code
        return None
    d = r.json()
    if not d.get("truncated"):
        return [e["path"] for e in d["tree"] if e["type"] == "blob"] + [e["path"] + "/" for e in d["tree"] if e["type"] == "tree"]
    info["tree_truncated"] = True
    paths, n = [], 0
    queue = [("", gh.get(f"/repos/{full}/git/trees/{branch}").json()["sha"])]
    while queue and n < 400:
        prefix, sha = queue.pop(0)
        rr = gh.get(f"/repos/{full}/git/trees/{sha}"); n += 1
        for e in rr.json().get("tree", []):
            p = prefix + e["path"]
            if e["type"] == "tree":
                paths.append(p + "/")
                if e["path"] not in SKIP_DIRS:
                    queue.append((p + "/", e["sha"]))
            elif e["type"] == "blob":
                paths.append(p)
    info["tree_walk_calls"] = n
    if queue:
        info["tree_walk_capped"] = True
    return paths


def _read(gh, full, branch, path):
    r = gh.get(f"/repos/{full}/contents/{path}", {"ref": branch}, raw=True)
    return r.text if r.status_code == 200 else ""


def _first_match(rx, text):
    m = rx.search(text)
    if not m:
        return None
    end = text.find("\n", m.end())
    return text[text.rfind("\n", 0, m.start()) + 1: end if end != -1 else len(text)].strip()[:160]


def verify_stack(gh, full, branch):
    """(approved, result). Django + project signal, DRF, PostgreSQL, models. Reads the tree, then the dependency files,
    then settings, compose and .env.example only if evidence is missing."""
    info, ev = {}, {}
    c0 = gh.calls["core"]
    paths = _tree(gh, full, branch, info)
    if paths is None:
        return False, {"reason": f"tree unavailable ({info.get('tree_error')})", **info}
    files = [p for p in paths if not p.endswith("/")]
    dirs = [p for p in paths if p.endswith("/")]
    models = [p for p in files if p.endswith("models.py") and not _nonprod(p)] + \
             [p for p in dirs if p.rstrip("/").split("/")[-1] == "models" and not _nonprod(p)]
    if not models:
        return False, {"reason": "no models.py or models/ outside tests/example/docs", **info, "api_calls": gh.calls["core"] - c0}
    ev["models"] = {"file": sorted(models, key=len)[0]}
    manage = [p for p in files if p.split("/")[-1] == "manage.py"]
    manage_prod = [p for p in manage if not _nonprod(p)]
    project_signal = sorted(manage_prod, key=len)[0] if manage_prod else None
    deps = [p for p in files if any(fnmatch.fnmatch(p.split("/")[-1], pat) for pat in DEP_PATTERNS)
            or re.search(r'(^|/)requirements/[^/]+\.txt$', p)]
    deps = [p for p in deps if not any(s in p.split("/") for s in SKIP_DIRS)]
    deps.sort(key=lambda p: (_nonprod(p), p.count("/"), p))
    for p in deps:
        if "django" in ev and "drf" in ev and "postgresql" in ev:
            break
        txt = _read(gh, full, branch, p)
        for key, rx in (("django", RE_DJANGO), ("drf", RE_DRF), ("postgresql", RE_PG_DEP)):
            if key not in ev:
                m = _first_match(rx, txt)
                if m:
                    ev[key] = {"file": p, "match": m}
    if "django" not in ev:
        return False, {"reason": "Django not found in dependency files", **info, "api_calls": gh.calls["core"] - c0}
    need_signal = project_signal is None
    if "drf" not in ev or "postgresql" not in ev or need_signal:
        extra = [p for p in files if re.search(r'(^|/)settings(/[^/]+)?\.py$', p)]
        extra += [p for p in files if re.search(r'(^|/)(docker-)?compose[^/]*\.ya?ml$', p)]
        extra += [p for p in files if p.split("/")[-1] in (".env.example", "env.example", ".env.sample")]
        if need_signal:
            extra += [p for p in files if p.split("/")[-1] in ("wsgi.py", "asgi.py")]
        extra = sorted(set(extra), key=lambda p: (_nonprod(p), p.count("/"), p))[:25]
        settings_ok = wsgi_ok = None
        for p in extra:
            if "drf" in ev and "postgresql" in ev and not need_signal:
                break
            txt = _read(gh, full, branch, p)
            if "drf" not in ev and p.endswith(".py"):
                m = _first_match(RE_DRF_SETTINGS, txt)
                if m:
                    ev["drf"] = {"file": p, "match": m}
            if "postgresql" not in ev:
                m = _first_match(RE_PG_CONF, txt)
                if m:
                    ev["postgresql"] = {"file": p, "match": m}
            if need_signal and p.endswith(".py"):
                if RE_SETTINGS.search(txt) and RE_SETTINGS2.search(txt):
                    settings_ok = settings_ok or p
                if RE_WSGI.search(txt):
                    wsgi_ok = wsgi_ok or p
        if need_signal:
            cand = [x for x in (settings_ok, wsgi_ok) if x]
            prod = [x for x in cand if not _nonprod(x)]
            project_signal = prod[0] if prod else (cand[0] if cand else None)
    if project_signal is None and manage:
        project_signal = manage[0]
    if project_signal is None:
        return False, {"reason": "no Django project signal", "evidence": ev, **info, "api_calls": gh.calls["core"] - c0}
    for key in ("drf", "postgresql"):
        if key not in ev:
            return False, {"reason": f"{key} not found", "evidence": ev, **info, "api_calls": gh.calls["core"] - c0}
    return True, {"stack_evidence": ev, "project_signal": project_signal, "possible_library": _nonprod(project_signal),
                  **info, "api_calls": gh.calls["core"] - c0}


# --- B1, B2, B3 ------------------------------------------------------------------------------------------------------
def _norm_kw(w):
    w = w.lower().strip()
    return w[:-1] if w.endswith("s") and len(w) > 3 else w


def b1_queries(intent, log):
    queries, skipped = [], []
    for t in intent["category_topics"]:
        parts = {_norm_kw(p) for p in t.split("-")}
        for kw in intent["keywords"]:
            if _norm_kw(kw) in parts or kw.lower() in t.lower().split("-"):
                skipped.append({"topic": t, "keyword": kw}); continue
            k = f'"{kw}"' if " " in kw.strip() else kw.strip()
            q = f"topic:django topic:{t} {k} in:name,description,topics,readme archived:false"
            if len(q) > 256:
                skipped.append({"topic": t, "keyword": kw, "reason": "too long"}); continue
            queries.append({"topic": t, "keyword": kw, "q": q})
    log["b1"] = {"queries": len(queries), "skipped_pairs": skipped}
    progress("A: keywords: " + ", ".join(intent["keywords"]))
    progress("A: topics: " + ", ".join(intent["category_topics"]))
    progress(f"B1: {len(queries)} queries ({len(skipped)} pairs skipped)")
    return queries


def b2_search_and_filter(gh, queries, log):
    """Runs the queries and keeps the repositories in the top quartile of at least Q_MIN queries. Q is counted on the raw
    list of each query, so filtering before the stack check does not change the result."""
    repos, results = {}, []
    for n, qd in enumerate(queries, 1):
        r = gh.get("/search/repositories", {"q": qd["q"], "sort": "stars", "order": "desc", "per_page": 10}, kind="search")
        d = r.json() if r.status_code == 200 else {}
        items = d.get("items", [])
        top = items[:math.ceil(len(items) / 4)] if items else []
        shown = ", ".join(f"{i['full_name']} ({i['stargazers_count']} stars)" for i in top) or "none"
        status = "" if r.status_code == 200 else f" (HTTP {r.status_code})"
        progress(f"B2: query {n} of {len(queries)} [{qd['topic']} + {qd['keyword']}]{status} {len(items)} results; "
                 f"top quartile: {shown}")
        results.append({**qd, "status": r.status_code, "total_count": d.get("total_count"),
                        "returned": [i["full_name"] for i in items]})
        for i in items:
            e = repos.setdefault(i["full_name"], {"item": i, "hits": []})
            e["hits"].append({"topic": qd["topic"], "keyword": qd["keyword"]})
        time.sleep(2.2)  # search API: 30 requests per minute
    q_top, q_total = {}, {}
    for q in results:
        ret = q["returned"]; cut = math.ceil(len(ret) / 4) if ret else 0
        for pos, full in enumerate(ret):
            q_total[full] = q_total.get(full, 0) + 1
            if pos < cut:
                q_top[full] = q_top.get(full, 0) + 1
    passed = {f: {**e, "q_top_quartile": q_top.get(f, 0), "queries_total": q_total.get(f, 0)}
              for f, e in repos.items() if q_top.get(f, 0) >= Q_MIN}
    log["b2"] = {"queries": results, "unique_repos": len(repos),
                 "q": {f: {"q_top_quartile": q_top.get(f, 0), "queries_total": q_total.get(f, 0),
                           "stars": e["item"]["stargazers_count"]} for f, e in repos.items()},
                 "passed_filter": sorted(passed)}
    progress(f"B2: {len(repos)} repositories found, {len(passed)} passed Q >= {Q_MIN}")
    order = sorted(passed, key=lambda f: (-passed[f]["q_top_quartile"], -passed[f]["item"]["stargazers_count"]))
    for f in order:
        e = passed[f]
        progress(f"B2: passed: {f} (Q={e['q_top_quartile']} of {e['queries_total']} queries, "
                 f"{e['item']['stargazers_count']} stars)")
    near = sorted((f for f in repos if q_top.get(f, 0) == Q_MIN - 1),
                  key=lambda f: -repos[f]["item"]["stargazers_count"])
    if near:
        more = f" (+{len(near) - 15} more)" if len(near) > 15 else ""
        progress(f"B2: near misses (Q={Q_MIN - 1}): " + ", ".join(near[:15]) + more)
    return passed


def b3_verify_and_rank(gh, passed, log):
    rows, eliminated = [], {}
    for n, (full, e) in enumerate(passed.items(), 1):
        progress(f"B3: checking the stack of {full} ({n} of {len(passed)})")
        i = e["item"]
        ok, res = verify_stack(gh, full, i["default_branch"])
        if not ok:
            eliminated[full] = res
            progress(f"B3: eliminated {full}: {res.get('reason', 'stack check failed')}")
            continue
        rows.append({"repo": full, "url": i["html_url"],
                     "metadata": {"description": i.get("description"), "topics": i.get("topics", []),
                                  "stars": i["stargazers_count"], "forks": i["forks_count"],
                                  "pushed_at": (i.get("pushed_at") or "")[:10], "default_branch": i["default_branch"]},
                     "q_top_quartile": e["q_top_quartile"], "queries_total": e["queries_total"],
                     "matched_keywords": sorted({h["keyword"] for h in e["hits"]}),
                     "stack_evidence": res["stack_evidence"], "project_signal": res["project_signal"],
                     "possible_library": res["possible_library"]})
    rows.sort(key=lambda r: (-r["metadata"]["stars"], -r["q_top_quartile"], -r["queries_total"]))
    rows = rows[:MAX_CANDIDATES]
    for n, r in enumerate(rows, 1):
        r["rank_b3"] = n
    log["b3"] = {"verified": len(passed), "approved": len(rows), "eliminated": eliminated, "api_calls": dict(gh.calls)}
    progress(f"B3: {len(rows)} candidate(s): " + ", ".join(r["repo"] for r in rows))
    for r in rows:
        progress(f"B3: rank {r['rank_b3']}: {r['repo']} ({r['metadata']['stars']} stars, Q={r['q_top_quartile']} of "
                 f"{r['queries_total']} queries)")
    if rows:
        progress(f"B3: going to mapping (top {TOP_MAPPED}): " + ", ".join(r["repo"] for r in rows[:TOP_MAPPED]))
    return rows


# --------------------------------------------------------------------------------------------------------------------
# C1: clone and catalog of the first TOP_MAPPED candidates
# --------------------------------------------------------------------------------------------------------------------
def backend_root(project_signal):
    """Folder of the Django project: the folder of manage.py; for a settings/wsgi/asgi signal, the parent of its package."""
    parts = project_signal.split("/")
    if parts[-1] == "manage.py":
        root = parts[:-1]
    else:
        root = parts[:-2] if len(parts) >= 2 else []
        if root and root[-1] == "settings":      # settings/ package: config/settings/base.py
            root = root[:-1]
    return "/".join(root) or "."


def check_migrations(root, out):
    """Catalog vs. the repository's own migrations (CreateModel, DeleteModel, RenameModel, in text order); writes
    migrations_check.json."""
    def kw(call, name, pos=None):
        for k in call.keywords:
            if k.arg == name:
                return k.value
        return call.args[pos] if pos is not None and len(call.args) > pos else None

    def const(node):
        return node.value if isinstance(node, ast.Constant) else None

    def op_name(call):
        f = call.func
        return f.attr if isinstance(f, ast.Attribute) else f.id if isinstance(f, ast.Name) else None

    state = {}
    for dp, dns, fns in os.walk(root):
        dns[:] = [d for d in dns if d not in {"node_modules", "venv", ".venv", "__pycache__", ".git"}]
        if os.path.basename(dp) != "migrations":
            continue
        app = os.path.relpath(os.path.dirname(dp), root).replace("\\", "/")
        models = state.setdefault(app, {})
        for fn in sorted(fns):
            if not fn.endswith(".py") or fn == "__init__.py":
                continue
            try:
                tree = ast.parse(open(os.path.join(dp, fn), encoding="utf-8-sig", errors="replace").read())
            except SyntaxError:
                continue
            for n in sorted((n for n in ast.walk(tree) if isinstance(n, ast.Call)), key=lambda n: (n.lineno, n.col_offset)):
                op = op_name(n)
                if op == "CreateModel":
                    name = const(kw(n, "name", 0))
                    if not name:
                        continue
                    opts = kw(n, "options"); proxy = managed = None
                    if isinstance(opts, ast.Dict):
                        for k, v in zip(opts.keys, opts.values):
                            if const(k) == "proxy": proxy = const(v)
                            if const(k) == "managed": managed = const(v)
                    models[name] = {"proxy": bool(proxy), "managed": managed is not False}
                elif op == "DeleteModel":
                    models.pop(const(kw(n, "name", 0)), None)
                elif op == "RenameModel":
                    old, new = const(kw(n, "old_name", 0)), const(kw(n, "new_name", 1))
                    if old in models:
                        models[new] = models.pop(old)
    cat = load_json(os.path.join(out, "models.json"), {})
    apps = sorted(state, key=len, reverse=True)

    def app_of(module):
        m = module.replace("\\", "/")
        return next((a for a in apps if a == "." or m.startswith(a + "/")), None)
    concrete = {}
    for c in cat.values():
        if not c["abstract"]:
            concrete.setdefault(app_of(c["module"]), set()).add(c["name"])
    report = {"apps_with_migrations": len(state), "per_app": {}, "missing_in_catalog": [], "not_in_migrations": []}
    for a, ms in state.items():
        names = concrete.get(a, set())
        miss, extra = sorted(set(ms) - names), sorted(names - set(ms))
        report["per_app"][a] = {"migrations": len(ms), "catalog": len(names), "missing_in_catalog": miss, "not_in_migrations": extra}
        report["missing_in_catalog"] += [f"{a}:{m}" + (" (proxy)" if ms[m]["proxy"] else "") for m in miss]
        report["not_in_migrations"] += [f"{a}:{m}" for m in extra]
    report["catalog_outside_migration_apps"] = sorted(concrete.get(None, set()))
    dump_json(os.path.join(out, "migrations_check.json"), report)
    return {"migrations": sum(len(v) for v in state.values()), "missing_in_catalog": len(report["missing_in_catalog"]),
            "not_in_migrations": len(report["not_in_migrations"])}


def head_commit(gh, full, branch):
    r = gh.get(f"/repos/{full}/commits/{branch}")
    if r.status_code != 200:
        raise RuntimeError(f"could not read the HEAD commit of {full}@{branch} ({r.status_code})")
    return r.json()["sha"]


def c1_map_candidates(P, gh, candidates):
    mapped, failed = [], []
    top = candidates[:TOP_MAPPED]
    for n, c in enumerate(top, 1):
        repo = c["repo"]
        progress(f"C1: cloning and mapping {repo} ({n} of {len(top)})")
        try:
            root = backend_root(c["project_signal"])
            commit = head_commit(gh, repo, c["metadata"]["default_branch"])
            dest = P.c("clones", slug(repo))
            head = mapping.clone_reference(f"https://github.com/{repo}.git", commit, root, dest)
            if root == ".":   # Django project at the repository root: the sparse checkout of "." brings only the root files
                mapping._git(["sparse-checkout", "disable"], cwd=dest)
            backend = str(dest / root)
            mdir = P.c("maps", slug(repo), "x").parent
            t0 = time.time()
            summary = {"tree": mapping.build_tree(backend, str(mdir)),
                       "models": mapping.models_catalog(backend, str(mdir)),
                       "catalog_text": mapping.catalog_text(str(mdir)),
                       "migrations_check": check_migrations(backend, str(mdir))}
            summary["seconds"] = round(time.time() - t0, 1)
            shutil.copyfile(mdir / "models_catalog.txt", mdir / "catalog.txt")
            mapped.append({"repo": repo, "commit": head, "backend_root": root, "map_dir": f"maps/{slug(repo)}",
                           "clone_dir": f"clones/{slug(repo)}", "stars": c["metadata"]["stars"],
                           "forks": c["metadata"]["forks"], "summary": summary})
        except Exception as exc:
            failed.append({"repo": repo, "reason": f"{type(exc).__name__}: {exc}"})
            log_error(P, "C1", f"{repo} left out: {type(exc).__name__}: {exc}")
    dump_json(P.c("mapped.json"), {"mapped": mapped, "failed": failed})
    progress(f"C1: {len(mapped)} mapped, {len(failed)} failed")
    return mapped, failed


# --------------------------------------------------------------------------------------------------------------------
# C4 and D
# --------------------------------------------------------------------------------------------------------------------
def c4_coverage(P, mapped):
    gl = load_json(P.c("glossary.json"))["concepts"]
    weights = {f["id"]: f["weight"] for f in load_json(P.c("intent.json"))["features"] if isinstance(f.get("weight"), int)}
    out = {}
    for m in mapped:
        mp = load_json(P.c("mapping", f"{slug(m['repo'])}.json"), {"concepts": []})
        covered = {x["id"] for x in mp["concepts"] if x.get("covered") is True}
        per, total = [], 0.0
        for rf in sorted(weights):
            cs = [c["id"] for c in gl if rf in c.get("features", [])]
            if not cs:
                continue
            k = sum(1 for i in cs if i in covered)
            frac = k / len(cs); total += weights[rf] * frac
            per.append({"rf": rf, "weight": weights[rf], "covered": k, "total": len(cs), "fraction": frac,
                        "contribution": weights[rf] * frac})
        out[m["repo"]] = {"per_feature": per, "weighted_total": round(total, 3),
                          "max": sum(weights[x["rf"]] for x in per),
                          "concepts_covered": len(covered & {c["id"] for c in gl}), "concepts": len(gl),
                          "mapping_out_of_standard": bool(mp.get("out_of_standard"))}
    dump_json(P.c("coverage.json"), out)
    return out


def d_select(P, mapped, coverage):
    cands = {c["repo"]: c for c in load_json(P.c("candidates.json"))["candidates"]}
    if len(mapped) == 1:
        best, rule = mapped[0], "single_candidate"
    else:
        ranked = sorted(mapped, key=lambda m: (-coverage[m["repo"]]["weighted_total"], -m["stars"]))
        best = ranked[0]
        tie = coverage[ranked[1]["repo"]]["weighted_total"] == coverage[best["repo"]]["weighted_total"]
        rule = "stars" if tie else "weighted_coverage"
    if P.repo.exists():
        raise RuntimeError(f"{P.repo} already exists; use a new session")
    shutil.move(str(P.c(best["clone_dir"])), str(P.repo))
    remove_other_clones(P)
    sel = {"repo": best["repo"], "url": f"https://github.com/{best['repo']}", "commit": best["commit"],
           "backend_root": best["backend_root"], "stack_evidence": cands[best["repo"]]["stack_evidence"],
           "weighted_total": coverage[best["repo"]]["weighted_total"], "decided_by": rule}
    dump_json(P.c("selection.json"), sel)
    write(P.c("selection_record.md"), selection_record(P, mapped, coverage, sel))
    return sel


def _force_remove(func, path, _exc):
    """git marks its object files read-only; on Windows rmtree needs the write bit back."""
    os.chmod(path, stat.S_IWRITE)
    func(path)


def remove_other_clones(P):
    """Deletes the clones of the candidates that were not chosen (their catalogs in maps/ stay)."""
    root = P.c("clones", "x").parent
    for d in (root.iterdir() if root.is_dir() else []):
        try:
            shutil.rmtree(d, onerror=_force_remove)
            progress(f"D: removed the clone of {d.name}")
        except Exception as exc:
            log_error(P, "D", f"could not remove the clone {d.name}: {type(exc).__name__}: {exc}")


def selection_record(P, mapped, coverage, sel):
    intent = load_json(P.c("intent.json"), {}); log = load_json(P.c("b_log.json"), {})
    cands = load_json(P.c("candidates.json"), {"candidates": []})["candidates"]
    L = [f"# Reference selection record ({datetime.date.today().isoformat()})", "",
         f"**Chosen:** {sel['repo']} @ `{sel['commit'][:9]}`, backend `{sel['backend_root']}`, rule `{sel['decided_by']}`, "
         f"weighted coverage {sel['weighted_total']}.", "",
         "## A. Intent", "", f"- keywords: {', '.join(intent.get('keywords', []))}",
         f"- topics: {', '.join(intent.get('category_topics', []))}", "", "| RF | weight | why |", "|---|---|---|"]
    L += [f"| {f['id']} | {f.get('weight')} | {f.get('why', '')} |" for f in intent.get("features", [])]
    L += ["", "## B. Search", "", f"- queries: {log.get('b1', {}).get('queries')}; skipped pairs: {len(log.get('b1', {}).get('skipped_pairs', []))}",
          f"- unique repositories: {log.get('b2', {}).get('unique_repos')}; passed Q >= {Q_MIN}: {len(log.get('b2', {}).get('passed_filter', []))}; "
          f"passed the stack check: {len(cands)}", "", "| rank | repo | stars | Q | queries |", "|---|---|---|---|---|"]
    L += [f"| {c['rank_b3']} | {c['repo']} | {c['metadata']['stars']} | {c['q_top_quartile']} | {c['queries_total']} |" for c in cands]
    L += ["", "## C. Mapping", "", "| repo | commit | models | migrations check | weighted coverage | concepts covered |",
          "|---|---|---|---|---|---|"]
    for m in mapped:
        cv = coverage[m["repo"]]; mc = m["summary"]["migrations_check"]
        L.append(f"| {m['repo']} | `{m['commit'][:9]}` | {m['summary']['models']['models']} | "
                 f"{mc['missing_in_catalog']} missing, {mc['not_in_migrations']} extra | {cv['weighted_total']} of {cv['max']} | "
                 f"{cv['concepts_covered']} of {cv['concepts']} |")
    failed = load_json(P.c("mapped.json"), {}).get("failed", [])
    if failed:
        L += ["", "Left out in C1: " + "; ".join(f"{f['repo']} ({f['reason']})" for f in failed)]
    return "\n".join(L) + "\n"
