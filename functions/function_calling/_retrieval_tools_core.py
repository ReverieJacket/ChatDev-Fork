"""Support code of the retrieval tools (functions/function_calling/retrieval_tools.py).

Paths come from the ChatDev context (graph_directory, vars):
- read-only views of the map (<session>/retrieval/map) and of the clone (<session>/retrieval/repo/<REF_BACKEND_ROOT>);
- output ceiling of 8,000 tokens per call;
- cap of 20 exploration calls per scenario, counted in work/counters/;
- one log line per call in work/tool_log.jsonl;
- checks of save_evidence and save_guide.
"""
import datetime
import io
import json
import os
import re
import threading
import time

from functions.edge_processor._retrieval_pipeline import Paths, dump_json, feature_of, load_json, read, write
from functions.edge_processor._retrieval_prompts import EVIDENCE_PARTS, ID_RE, parse_requirements, reference_names, section

CAP = 30
L = 8000
MAX_REFUSALS = 3
MARKERS = ("[covered]", "[partial]", "[not covered]", "[not verified]")
SECTION_TITLES = ["Feature objective and coverage", "Libraries and their roles", "Structural pattern",
                  "Core components", "Call flow", "Implementation steps", "Differences and pitfalls"]


def ntok(s):
    return len(s) // 4


def _lines(text):
    """Lines split only at "\n", as Python counts them (str.splitlines also splits at \x0c, \x1c-\x1e, \x85, \u2028
    and \u2029, which would shift the line numbers against the map)."""
    return io.StringIO(text, newline="\n").readlines()


# --------------------------------------------------------------------------------------------------------------------
# Session: paths and map (cached per map folder)
# --------------------------------------------------------------------------------------------------------------------
_CACHE = {}


class Session:
    def __init__(self, ctx):
        self.P = Paths(ctx)
        self.root = str(self.P.backend())
        key = str(self.P.map)
        with _IO:
            self._load(key)
        self.m = _CACHE[key]
        self.T, self.G, self.R, self.S, self.MD, self.FL = (self.m[k] for k in ("T", "G", "R", "S", "MD", "FL"))

    @staticmethod
    def _load(key):
        if key not in _CACHE:
            M = lambda f: json.load(open(os.path.join(key, f), encoding="utf-8"))
            G = M("graph.json")
            _CACHE[key] = {"T": M("tree.json"), "G": G, "R": M("routes.json"), "S": M("schema.json"),
                           "MD": M("modules.json"), "FL": M("framework_links.json"),
                           "NODES": {n["id"]: n for n in G["nodes"]},
                           "CATALOG": open(os.path.join(key, "models_catalog.txt"), encoding="utf-8").read().splitlines()}

    # files of the clone
    def src(self, path):
        return open(os.path.join(self.root, path), encoding="utf-8-sig", errors="replace").read()

    def numbered(self, path, a=1, b=10 ** 9):
        return "".join(f"{i:>5} {l}" for i, l in enumerate(_lines(self.src(path))[a - 1:b], a))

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
        hits = [f">>> {i}: {l.strip()}" for i, l in enumerate(_lines(s.src(path)), 1) if q in l.lower()][:50]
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
    if class_id not in s.T["classes"] and class_id in s.T["functions"]:
        return f"# '{class_id}' is a function, shown as such\n" + view_function_details(s, class_id)
    c = s.T["classes"][class_id]
    out = s.numbered(c["module"], c["start"], c["end"]) + _neighborhood(s, class_id)
    if ntok(out) > L:
        out = f"# reduced by AST (class above 8000 tokens)\n{_class_skeleton(s, class_id)}" + _neighborhood(s, class_id)
    return out


def view_function_details(s, function_id):
    if function_id not in s.T["functions"] and function_id in s.T["classes"]:
        return f"# '{function_id}' is a class, shown as such\n" + view_class_details(s, function_id)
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


ROUTE_HANDLERS_SHOWN = 60


def list_routes(s, pattern):
    """Routes grouped by handler: one line per handler with its methods and paths."""
    q = pattern.lower(); by = {}
    for f in s.R["facts"]:
        h = f["symbol"]["qualifiedName"]
        if q in f["channel"].lower() or q in h.lower():
            by.setdefault(h, set()).add(f"{f['method']} {f['channel']}")
    lines = [f"{h}: " + "; ".join(sorted(v)) for h, v in sorted(by.items())]
    if not lines:
        return "No routes."
    head = ""
    if len(lines) > ROUTE_HANDLERS_SHOWN:
        head = f"{len(lines)} handlers match; showing {ROUTE_HANDLERS_SHOWN}. Use a more specific pattern (a path segment or a handler name).\n"
        lines = lines[:ROUTE_HANDLERS_SHOWN]
    return cap_list(head + "\n".join(lines), "handlers")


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
    sims = [k for k in list(s.T["classes"]) + list(s.T["functions"])
            if k != symbol and k.split("#")[-1].split(".")[-1].lower() == name][:8]
    if sims:
        msg += "\nSymbols with this name: " + ", ".join(sims)
    return msg


EXPLORATION = {f.__name__: f for f in (list_models, list_repository_structure, search_keyword_include_code, view_file_content,
                                       view_class_details, view_function_details, find_references, find_dependencies,
                                       list_routes, orm_usage)}


# --------------------------------------------------------------------------------------------------------------------
# Counters, flags, log
# --------------------------------------------------------------------------------------------------------------------
# The map instances of a node may run in parallel threads of the same process (max_parallel in the YAML).
# _IO serializes the writes and the read-modify-write cycles of files shared by the instances.
_IO = threading.RLock()


def counter(P, scenario):
    return load_json(P.w("counters", f"{scenario}.json"), {"calls": 0, "evidence_refusals": 0})


def save_counter(P, scenario, c):
    with _IO:
        dump_json(P.w("counters", f"{scenario}.json"), c)


def no_coverage_flag(P, feature):
    return P.w("no_coverage", f"{feature}.flag").exists()


def log_call(P, name, scenario, counted, args, out):
    line = json.dumps({"t": datetime.datetime.now().isoformat(timespec="seconds"), "tool": name, "scenario": scenario,
                       "counted": counted, "args": {k: v for k, v in args.items() if k not in ("content", "entities")},
                       "result_tokens": ntok(out)}, ensure_ascii=False) + "\n"
    with _IO, open(P.w("tool_log.jsonl"), "a", encoding="utf-8") as fh:
        fh.write(line)


# --------------------------------------------------------------------------------------------------------------------
# One scenario at a time per feature
# --------------------------------------------------------------------------------------------------------------------
# Scenarios of different features may be explored in parallel, but the scenarios of one feature run one at a time,
# in the order of the requirements: read_evidence must see the evidence of the earlier scenarios, and the
# no-coverage rule looks at the first evidence saved for the feature. The first tool call of a scenario waits while
# another scenario of its feature is open; the scenario is closed when its evidence is saved.
# A scenario that stops without saving (model error, round limit) is closed as soon as its thread calls a tool for
# another scenario: the instances of a map run one at a time in each worker thread, and the tools run in the thread of
# their instance, so a new scenario in the same thread means the earlier instance is over. When the thread gets no
# other scenario, the scenario is closed after FEATURE_LEASE seconds without any tool call of it.
FEATURE_LEASE = float(os.environ.get("RETRIEVAL_FEATURE_LEASE", "960"))
_GATE = threading.Condition()
_OWNERS = {}    # (run folder, feature) -> {"scenario", "seen"}
_WAITING = {}   # (run folder, feature) -> set of waiting scenarios
_THREADS = {}   # (run folder, thread id) -> scenario of the instance running in that thread


def _release_ended(P, scenario):
    """Called under _GATE: closes the scenario that ran before in this thread when it is not `scenario` (its instance
    ended without saving the evidence)."""
    tkey = (str(P.root), threading.get_ident())
    prev = _THREADS.get(tkey)
    _THREADS[tkey] = scenario
    if not prev or prev == scenario or P.w("evidence", f"{prev}.md").exists():
        return
    key = (str(P.root), feature_of(prev))
    if _OWNERS.get(key, {}).get("scenario") == prev:
        del _OWNERS[key]
        _log_out_of_standard(P, f"scenario {prev}", ["its instance ended without saving the evidence (model error or "
                                                     "round limit)"], prefix="released")
        _GATE.notify_all()


def _scenario_order(P):
    order = {}
    for f in load_json(P.w("features.json"), {"features": []})["features"]:
        for sc in f["scenarios"]:
            order[sc["id"]] = len(order)
    return order


def gate_enter(P, scenario):
    """Blocks until `scenario` may run: no other scenario of its feature is open, and no earlier scenario of the
    feature is waiting. Refreshes the lease when the scenario is already open."""
    if not scenario or "." not in str(scenario) or P.w("evidence", f"{scenario}.md").exists():
        return
    key = (str(P.root), feature_of(scenario))
    order = _scenario_order(P)
    with _GATE:
        _release_ended(P, scenario)
        _WAITING.setdefault(key, set()).add(scenario)
        try:
            while True:
                o = _OWNERS.get(key)
                if o and o["scenario"] == scenario:
                    o["seen"] = time.monotonic(); return
                free = o is None or P.w("evidence", f"{o['scenario']}.md").exists()
                if not free and time.monotonic() - o["seen"] > FEATURE_LEASE:
                    _log_out_of_standard(P, f"scenario {o['scenario']}", [f"no tool call for {int(FEATURE_LEASE)} s and no evidence saved; "
                                                                         f"{scenario} goes on without it"], prefix="released")
                    free = True
                first = min(_WAITING[key], key=lambda x: order.get(x, 10 ** 6))
                if free and first == scenario:
                    _OWNERS[key] = {"scenario": scenario, "seen": time.monotonic()}
                    return
                _GATE.wait(timeout=5)
        finally:
            _WAITING[key].discard(scenario)


def gate_reset(P):
    """Forgets the open scenarios and the threads of this run. Called between two maps, when no instance is running."""
    root = str(P.root)
    with _GATE:
        for d in (_OWNERS, _THREADS):
            for k in [k for k in d if k[0] == root]:
                del d[k]
        _GATE.notify_all()


def gate_leave(P, scenario):
    """Closes the scenario after its evidence is saved and wakes the waiting scenarios."""
    key = (str(P.root), feature_of(scenario))
    with _GATE:
        if _OWNERS.get(key, {}).get("scenario") == scenario:
            del _OWNERS[key]
        _GATE.notify_all()


def _exploration_guard(P, scenario):
    """None when the scenario may explore, else the message to return."""
    if not scenario:
        return "ERROR: argument 'scenario' is required (the scenario id, RFxx.n)."
    if no_coverage_flag(P, feature_of(scenario)):
        return (f"Feature {feature_of(scenario)} is confirmed as having no reference coverage. Do not explore: save a minimal "
                "evidence with save_evidence, with every Traceability step marked not covered.")
    return None


def run_exploration(name, ctx, scenario, **args):
    """Runs one exploration tool with the cap, the no-coverage answer, the error messages and the log. The output
    starts with the call number, which the evidence cites."""
    s = Session(ctx); P = s.P; counted = False
    gate_enter(P, scenario)
    try:
        out = _exploration_guard(P, scenario)
        if out is None:
            c = counter(P, scenario)
            if c["calls"] >= c.get("cap", CAP):
                out = f"LIMIT REACHED: {CAP} exploration calls for {scenario}. Save the evidence now with save_evidence."
            else:
                c["calls"] += 1; save_counter(P, scenario, c); counted = True
                out = f"[call {c['calls']}]\n" + EXPLORATION[name](s, **args)
    except KeyError as e:
        out = not_found(s, str(e).strip("'"))
    except TypeError as e:
        out = f"ERROR: bad arguments for {name}: {e}"
    except Exception as e:
        out = f"ERROR: {type(e).__name__}: {e}"
    log_call(P, name, scenario, counted, {"scenario": scenario, **{k: v for k, v in args.items() if v is not None}}, out)
    return out


VIEW_SYMBOLS_MAX = 10


def _reduced(s, ident):
    """Short form of a symbol, used when the output budget of a view_symbols call is spent."""
    if ident in s.T["classes"]:
        return "# reduced (output budget of this call spent)\n" + _class_skeleton(s, ident)
    if ident in s.T["functions"]:
        f = s.T["functions"][ident]
        return "# reduced (output budget of this call spent)\n" + "\n".join(f["decorators"] + [f"{f['header']} ...   # l. {f['start']}-{f['end']}"])
    p = s.norm(ident)
    if p.endswith(".py") and any(m["path"] == p for m in s.T["modules"].values()):
        return _skeleton(s, p)
    return "# not shown (output budget of this call spent); read it in another call"


def run_view_symbols(ctx, scenario, ids):
    """Reads several classes, functions or files in one call. Each id counts as one exploration call and gets its
    own call number and log line, as if read by view_class_details, view_function_details or view_file_content."""
    s = Session(ctx); P = s.P
    gate_enter(P, scenario)
    items = as_list(ids) if not isinstance(ids, str) else [ids]
    items = [str(x).strip() for x in (items or []) if str(x).strip()]
    stop = _exploration_guard(P, scenario)
    if stop:
        log_call(P, "view_symbols", scenario, False, {"scenario": scenario, "ids": items}, stop)
        return stop
    if not items:
        return "ERROR: \"ids\" must be a list of ids ('path/file.py#Class', 'path/file.py#func', 'path/file.py#Class.method' or a file path)."
    parts, used = [], 0
    if len(items) > VIEW_SYMBOLS_MAX:
        parts.append(f"Only the first {VIEW_SYMBOLS_MAX} ids are read in one call.")
        items = items[:VIEW_SYMBOLS_MAX]
    for ident in items:
        c = counter(P, scenario)
        if c["calls"] >= c.get("cap", CAP):
            parts.append(f"LIMIT REACHED: {CAP} exploration calls for {scenario}. Save the evidence now with save_evidence.")
            break
        if "#" in ident and (ident in s.T["functions"] and ident not in s.T["classes"]):
            name, args = "view_function_details", {"function_id": ident}
        elif "#" in ident:
            name, args = "view_class_details", {"class_id": ident}
        else:
            name, args = "view_file_content", {"file_path": ident}
        c["calls"] += 1; save_counter(P, scenario, c)
        try:
            out = EXPLORATION[name](s, **args)
            if used + ntok(out) > L:
                out = _reduced(s, ident)
        except KeyError as e:
            out = not_found(s, str(e).strip("'"))
        except Exception as e:
            out = f"ERROR: {type(e).__name__}: {e}"
        used += ntok(out)
        log_call(P, name, scenario, True, {"scenario": scenario, **args}, out)
        parts.append(f"[call {c['calls']}] {ident}\n{out}")
    return "\n\n".join(parts)


def run_logged(name, ctx, fn, **args):
    P = Paths(ctx)
    sc = args.get("scenario")
    if name in ("read_evidence", "save_evidence") and sc:
        gate_enter(P, sc)
    try:
        out = fn(P, **args)
    except Exception as e:
        out = f"ERROR: {type(e).__name__}: {e}"
    log_call(P, name, sc, False, args, out)
    if name == "save_evidence" and sc and str(out).startswith("evidence saved"):
        gate_leave(P, sc)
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


STATUSES = ("covered", "partial", "not covered", "not verified")
READ_TOOLS = ("view_class_details", "view_function_details", "view_file_content")
STEP_LINE = re.compile(r"^\s*(Given|When|Then|And|But)\b.*$")


def as_list(x):
    """Some models send a JSON array as a string; accept both."""
    if isinstance(x, str):
        try:
            x = json.loads(x)
        except Exception:
            return None
    return x if isinstance(x, list) else None


def _norm_status(x):
    return re.sub(r"[\s_\-\[\]]+", " ", str(x or "")).strip().lower()


def _step_texts(sc):
    if sc.get("rules"):          # RFxx.0: the rules of the feature description
        return list(sc["rules"])
    return [ln.strip() for ln in sc["text"].splitlines()[1:] if STEP_LINE.match(ln)]


def _scenario_calls(P, scenario):
    """Counted exploration calls of the scenario, in order: [(n, tool, args)], n starting at 1."""
    out = []
    p = P.w("tool_log.jsonl")
    if p.exists():
        for l in open(p, encoding="utf-8"):
            try:
                d = json.loads(l)
            except Exception:
                continue
            if d.get("scenario") == scenario and d.get("counted"):
                out.append((len(out) + 1, d.get("tool"), d.get("args", {})))
    return out


def _opening_call(calls, cid):
    p, q = cid.split("#", 1); cls = f"{p}#{q.split('.')[0]}"
    for n, tool, a in calls:
        ident = a.get("class_id") or a.get("function_id")
        if tool in ("view_class_details", "view_function_details") and ident in (cid, cls):
            return n
        if tool == "view_file_content" and str(a.get("file_path", "")).lstrip("./") == p:
            return n
    return None


def _check_traceability(s, scenario, traceability, components_text, feat_flagged):
    """Returns (errors, rows). rows: one dict per Gherkin step, in order, with the rendered fields."""
    P = s.P
    _, sc = _scenario_info(P, scenario)
    if sc is None:
        return [f"unknown scenario '{scenario}'"], []
    texts = _step_texts(sc); n = len(texts)
    calls = _scenario_calls(P, scenario); ncalls = len(calls)
    known = set(s.T["classes"]) | set(s.T["functions"])
    errs, by = [], {}
    items = as_list(traceability)
    if items is None:
        return ["traceability must be a list with one object per Gherkin step: "
                "{\"step\": <number>, \"status\": \"covered|partial|not covered|not verified\", \"components\": [...], "
                "\"calls\": [...], \"note\": \"...\"}"], []
    for i, it in enumerate(items, 1):
        if not isinstance(it, dict):
            errs.append(f"traceability item {i} is not an object"); continue
        try:
            k = int(it.get("step"))
        except Exception:
            errs.append(f"traceability item {i}: \"step\" must be the step number (1 to {n})"); continue
        if not 1 <= k <= n:
            errs.append(f"traceability item {i}: step {k} does not exist (the scenario has {n} steps)"); continue
        if k in by:
            errs.append(f"step {k} appears more than once"); continue
        by[k] = it
    missing = [k for k in range(1, n + 1) if k not in by]
    if missing:
        errs.append("missing steps: " + ", ".join(f"{k} ({texts[k - 1][:60]})" for k in missing))
    rows = []
    for k in range(1, n + 1):
        it = by.get(k, {})
        st = _norm_status(it.get("status"))
        comps = []
        for c in as_list(it.get("components")) or []:
            c = str(c).strip().strip("`").rstrip(".")
            if "#" in c and c not in known:      # a field or attribute of a class: keep the class
                head = c.split("#", 1)[0] + "#" + c.split("#", 1)[1].split(".")[0]
                c = head if head in known else c
            if c and c not in comps:
                comps.append(c)
        given = as_list(it.get("calls")) or []
        note = str(it.get("note") or "").strip()
        if k in by and st not in STATUSES:
            errs.append(f"step {k}: status must be one of {', '.join(STATUSES)}")
        nums = []
        for x in given:      # numbers that are not calls of this scenario are ignored
            try:
                x = int(str(x).strip().lstrip("#"))
            except Exception:
                continue
            if 1 <= x <= ncalls:
                nums.append(x)
        if st in ("covered", "partial"):
            ids = [c for c in comps if ID_RE.fullmatch(c)]
            if not ids:
                errs.append(f"step {k} is {st}: \"components\" must list the component id(s) (path/file.py#Name) that show it")
            for c in comps:
                if not ID_RE.fullmatch(c):
                    errs.append(f"step {k}: '{c}' is not a component id (path/file.py#Name)")
                elif c not in known and c.split(".")[0] not in known:
                    errs.append(f"step {k}: component '{c}' is not in the map")
            for c in ids:
                o = _opening_call(calls, c)
                if o and o not in nums:
                    nums.append(o)
        if st == "not covered" and not feat_flagged:
            if not nums:
                errs.append(f"step {k} is not covered: \"calls\" must list the calls that looked for the behavior")
            elif not any(calls[x - 1][1] in READ_TOOLS for x in nums):
                errs.append(f"step {k} is not covered: cite at least one call that opened code (view_class_details, "
                            "view_function_details or view_file_content) where the behavior would be; searches alone do not show absence")
        if feat_flagged and st in ("covered", "partial"):
            errs.append("this feature is confirmed as having no reference coverage: mark every step not covered")
        rows.append({"step": k, "text": texts[k - 1], "status": st, "components": comps, "calls": sorted(set(nums)), "note": note})
    lines = [f"{r['note']} {' '.join(r['components'])}" for r in rows if r["status"] in ("covered", "partial")]
    unread = _unread_citations(s, lines)
    if unread:
        errs.append("these components are cited on covered or partial steps but were never opened with view_class_details, "
                    "view_function_details or view_file_content in this run; open them, or do not cite them: " + ", ".join(unread[:12]))
    if any(r["status"] in ("covered", "partial") for r in rows) and not ID_RE.findall(components_text or ""):
        errs.append("components must list the confirmed components with id (path/file.py#Name), role and signature")
    return list(dict.fromkeys(errs)), rows


def _render_evidence(rows, components, flow, differences, not_verified):
    out = ["## 1. Traceability"]
    for r in rows:
        ln = f"- {r['text']} — {r['note'] or '(no note)'}"
        if r["components"]:
            ln += " — components: " + ", ".join(r["components"])
        if r["calls"]:
            ln += " — call " + ", ".join(map(str, r["calls"]))
        out.append(ln + f" [{r['status'] or 'not verified'}]")
    for title, body in (("2. Components", components), ("3. Flow", flow), ("4. Differences and pitfalls", differences),
                        ("5. Not verified", not_verified)):
        out += ["", f"## {title}", (body or "").strip() or "(none)"]
    return "\n".join(out) + "\n"


DIFF_KINDS = ("[requirement only]", "[reference only]", "[pitfall]")
DIFF_MARKUP = "*_ \"'`\u201c\u201d\u2018\u2019"   # emphasis and quotes the model may put around the kind
DIFF_NONE = re.compile(r"^\(?\s*(none|no differences?( found)?|nothing)\s*\)?\s*\.?$", re.I)   # a bullet saying there is none


def _check_differences(differences):
    """Each top-level bullet of "differences" starts with its kind, so that the synthesis knows the direction of each
    difference: a [reference only] rule is never turned into a requirement."""
    bad = []
    for ln in (differences or "").splitlines():
        m = re.match(r"^[-*]\s+(.*)", ln)          # top-level bullets only (no indentation)
        if m and not m.group(1).lstrip(DIFF_MARKUP).lower().startswith(DIFF_KINDS) and not DIFF_NONE.match(m.group(1).strip(DIFF_MARKUP)):
            bad.append(m.group(1)[:80])
    if bad:
        return ["each bullet of \"differences\" must start with [requirement only], [reference only] or [pitfall]; "
                "without it: " + " | ".join(bad[:5])]
    return []


def _markdown(x):
    """A markdown field sent as a list (or as a JSON array in a string) becomes one bullet per item."""
    items = x if isinstance(x, list) else (as_list(x) if isinstance(x, str) and x.lstrip().startswith("[") else None)
    if items is None:
        return x if isinstance(x, str) else ("" if x is None else str(x))
    return "\n".join("- " + re.sub(r"^\s*[-*]\s+", "", str(i).strip()) for i in items if str(i).strip())


def save_evidence(ctx, scenario, traceability, components="", flow="", differences="", not_verified=""):
    components, flow, differences, not_verified = (_markdown(v) for v in (components, flow, differences, not_verified))
    s = Session(ctx); P = s.P
    feat = feature_of(scenario)
    flagged = no_coverage_flag(P, feat)
    errs, rows = _check_traceability(s, scenario, traceability, components, flagged)
    errs += _check_differences(differences)
    c = counter(P, scenario)
    if errs and c["evidence_refusals"] < MAX_REFUSALS:
        c["evidence_refusals"] += 1; save_counter(P, scenario, c)
        return "REFUSED (attempt %d of %d). Fix and call save_evidence again:\n- " % (c["evidence_refusals"], MAX_REFUSALS) + "\n- ".join(errs)
    d = P.w("evidence", "x").parent
    # the no-coverage confirmation looks at the first scenario of the feature, not at the rules of its description
    others = [f for f in os.listdir(d) if f.startswith(feat + ".") and f != f"{feat}.0.md"] if d.is_dir() else []
    first = not scenario.endswith(".0") and not others
    text = _render_evidence(rows, components, flow, differences, not_verified)
    if errs:
        text = "<!-- OUT OF STANDARD: " + "; ".join(errs)[:500] + " -->\n" + text
        _log_out_of_standard(P, f"evidence of {scenario}", errs)
    write(P.w("evidence", f"{scenario}.md"), text)
    msg = f"evidence saved for {scenario}" + (" (out of standard)" if errs else "")
    if first and rows and all(r["status"] == "not covered" for r in rows):
        mp = load_json(P.w("concepts", f"{feat}.json"), {"entities": []})
        # concepts saved out of standard (after refusals) do not count as confirmation of no coverage
        confs = ["out of standard"] if mp.get("out_of_standard") else None
        confs = confs or [cd.get("confidence", "") for e in mp.get("entities", []) for cd in e.get("candidates", [])] or ["no match"]
        if all(cf in ("low", "no match") for cf in confs):
            write(P.w("no_coverage", f"{feat}.flag"), f"confirmed by {scenario}\n")
            msg += f"; feature {feat} confirmed as having no reference coverage"
    return msg


def missing_evidence(P, scenarios):
    """The scenarios of the list without a saved evidence."""
    return [sid for sid in scenarios if not P.w("evidence", f"{sid}.md").exists()]


def prepare_retry(P, scenario):
    """New budget for a scenario explored again: CAP more exploration calls (the call numbers go on from the earlier
    attempt, so the log and the citations stay consistent) and no evidence refusal counted."""
    c = counter(P, scenario)
    c["cap"] = c["calls"] + CAP; c["evidence_refusals"] = 0; c["retried"] = True
    save_counter(P, scenario, c)


def save_unverified(P, scenario, reason):
    """Evidence of a scenario that could not be explored: every step not verified, with the reason."""
    _, sc = _scenario_info(P, scenario)
    rows = [{"step": k, "text": tx, "status": "not verified", "components": [], "calls": [], "note": reason}
            for k, tx in enumerate(_step_texts(sc) if sc else [], 1)]
    text = "<!-- NOT EXPLORED: " + reason + " -->\n" + _render_evidence(rows, "", "", "", reason)
    write(P.w("evidence", f"{scenario}.md"), text)
    _log_out_of_standard(P, f"evidence of {scenario}", [reason], prefix="saved as not verified")


# --------------------------------------------------------------------------------------------------------------------
# Guide tool
# --------------------------------------------------------------------------------------------------------------------
PATH_RE = re.compile(r"\b[\w\-]+(?:/[\w\-]+)*/[\w\-]+\.py\b")


def _code_without_comments(text):
    """Code blocks and `inline code` of the guide, without Python comments (a comment is prose, not an identifier)."""
    blocks = re.findall(r"```.*?```", text, re.S)
    code = "\n".join(re.sub(r"#[^\n]*", "", b) for b in blocks)
    return code + "\n" + "\n".join(re.findall(r"`([^`\n]+)`", re.sub(r"```.*?```", "", text, flags=re.S)))


def _identifier_use(name):
    """Pattern of a single-word name used as an identifier in code: class header, base, call, attribute access,
    import, type annotation or the whole content of an inline code span."""
    n = re.escape(name)
    return re.compile(r"(?:\bclass\s+" + n + r"\b|\b" + n + r"\s*[\(\.\[]|[\(,]\s*" + n + r"\s*[\),]|\bimport\s+" + n
                      + r"\b|[:>]\s*" + n + r"\b|^\s*" + n + r"\s*$)", re.M)


REFERENCE_PHRASES = [(re.compile(r"\bThe reference's\b"), "A common implementation's"),
                     (re.compile(r"\bthe reference's\b"), "a common implementation's"),
                     (re.compile(r"\bThe reference\b"), "A common implementation"),
                     (re.compile(r"\bthe reference\b"), "a common implementation")]


def neutralize_reference_phrases(text):
    """Replaces "the reference" by "a common implementation": the developer never sees the reference, and a pitfall
    describes the wrong pattern without attributing it. Code blocks are left as they are."""
    parts = re.split(r"(```.*?```)", text, flags=re.S)
    for i in range(0, len(parts), 2):
        lines = parts[i].split("\n")
        for j, ln in enumerate(lines):
            # a coverage line of section 1 says what the learned pattern covers: "the pattern", not "a common implementation"
            cov = re.match(r"^\s*[-*]\s*RF\d\d\.\d+\b[^:\n]*:\s*(covered|partial|not covered)\b", ln, re.I)
            for rx, rep in REFERENCE_PHRASES:
                if cov:
                    rep = "The pattern's" if rep.startswith("A common") and "'s" in rep else \
                          "the pattern's" if "'s" in rep else ("The pattern" if rep[0] == "A" else "the pattern")
                ln = rx.sub(rep, ln)
            lines[j] = ln
        parts[i] = "\n".join(lines)
    return "".join(parts)


def _reference_hits(text, names):
    """Reference names found in the guide. Names with an inner capital or an underscore are searched in the whole text;
    single-word names (often common English words, such as Session or State) only when code uses them as identifiers
    (comments excluded)."""
    code = _code_without_comments(text)
    hits = []
    for n in names:
        if re.search(r"[a-z0-9][A-Z]", n) or "_" in n:
            found = re.search(r"(?<![\w])" + re.escape(n) + r"(?![\w])", text)
        else:
            found = _identifier_use(n).search(code)
        if found:
            hits.append(n)
    hits += sorted(set(PATH_RE.findall(text)))
    if "(reference:" in text:
        hits.append("(reference: ...)")
    return hits


def class_of(cid):
    """The class id of a component id (path#Class.method -> path#Class); the id itself otherwise."""
    path, _, name = cid.partition("#")
    return f"{path}#{name.split('.')[0]}" if name else cid


def _unit_headings(s4):
    """Titles of the units and components of section 4 (markdown headings), without numbering."""
    return [re.sub(r"^\d+(\.\d+)*\.?\s*", "", h).strip() for h in re.findall(r"^#{2,6}\s*(.+?)\s*$", s4 or "", re.M)]


def _resolve_unit(unit, shared_units, headings):
    """('shared', name) when the unit names a SHARED unit, ('guide', name) when it names a unit of this guide, else
    (None, None). Exact names first; then a name contained in the given text (e.g. 'comment endpoints (Base view and
    permission unit)'), the longest one."""
    u = unit.strip()
    if u in shared_units:
        return "shared", u
    if u in headings:
        return "guide", u
    low = u.lower()

    def variants(n):   # the title, the title without its parenthesis, and what the parenthesis names
        base = re.sub(r"\s*\(.*?\)\s*", " ", n).strip()
        return [v for v in [n, base, *re.findall(r"\(([^)]*)\)", n)] if len(v.strip()) >= 10 and v.strip().upper() != "SHARED"]
    for kind, names in (("guide", headings), ("shared", shared_units)):
        hit = sorted(((n, v) for n in names if n for v in variants(n) if v.lower() in low), key=lambda x: len(x[1]), reverse=True)
        if hit:
            return kind, hit[0][0]
    return None, None


def _trace_check(P, item, trace, comps, covered, text, s45, shared_units, shared_comps, shared_classes=frozenset(), s4=""):
    """Checks the trace against the inventory. Returns (errors, normalized trace).
    A trace item points to a SHARED unit ("shared_unit", or a "unit" that names one) or to a unit of this guide
    ("unit", the title of a unit or component of section 4, or a name the guide uses). A component supporting a
    covered step may point to a SHARED unit when it is shared: the same component or its class is in the inventory of
    two or more features."""
    errs, out, seen = [], [], set()
    headings = _unit_headings(s4)
    allowed_msg = ("allowed names: SHARED units: " + (", ".join(sorted(shared_units)) or "(none)")
                   + "; units of this guide (section 4 headings): " + (", ".join(headings) or "(none)"))
    bad_unit = False
    by_name = {}
    for c in comps:
        by_name.setdefault(c.split("#", 1)[1], []).append(c)
        by_name.setdefault(c.split("#", 1)[1].split(".")[-1], []).append(c)
    items = as_list(trace)
    if items is None:
        return ["trace must be a list with one object per inventory component: {\"reference\": \"<id>\", \"unit\": \"...\"} "
                "or {\"reference\": \"<id>\", \"dropped\": \"<reason>\"}"], []
    for i, t in enumerate(items, 1):
        if not isinstance(t, dict):
            errs.append(f"trace item {i} is not an object"); continue
        ref = str(t.get("reference") or "").strip()
        cid = ref if ref in comps else (by_name.get(ref, [None])[0] if len(by_name.get(ref, [])) == 1 else None)
        if cid is None:
            errs.append(f"trace item {i}: '{ref}' is not an id of the inventory"); continue
        if cid in seen:
            errs.append(f"trace: '{cid}' appears more than once"); continue
        seen.add(cid)
        su = str(t.get("shared_unit") or "").strip()
        unit, dropped = str(t.get("unit") or "").strip(), str(t.get("dropped") or "").strip()
        if item == "SHARED" and su and not unit:   # in SHARED, its own units are units of this guide
            unit, su = su, ""
        if not unit and not dropped and not su:
            errs.append(f"trace: '{cid}' needs a \"shared_unit\", a \"unit\" or a \"dropped\" reason"); continue
        if cid in covered and not (unit or su):
            errs.append(f"trace: '{cid}' supports a covered step and cannot be dropped: give the unit that covers it"); continue
        if su:
            kind, name = ("shared", su) if su in shared_units else (None, None)
        elif unit:
            kind, name = _resolve_unit(unit, shared_units, headings)
        else:
            kind, name = None, None
        if su and kind is None:
            errs.append(f"trace: shared_unit '{su}' (for {cid}) is not a SHARED unit"); bad_unit = True; continue
        is_shared = cid in shared_comps or class_of(cid) in shared_classes
        if unit or su:
            if kind == "shared":
                if cid in covered and not is_shared and name not in s45:
                    errs.append(f"trace: '{cid}' supports a covered step and is used by this feature only: give a unit of "
                                f"section 4 of this guide, not the SHARED unit '{name}'"); bad_unit = True
                out.append({"reference": cid, "unit": name, "shared": True}); continue
            if kind == "guide":
                out.append({"reference": cid, "unit": name}); continue
            # free name: accepted when the guide uses it (and, for a covered step, when sections 4 or 5 do)
            if cid in covered and unit not in s45:
                errs.append(f"trace: unit '{unit}' (for {cid}, which supports a covered step) is not a unit of section 4 "
                            "or 5 nor a SHARED unit"); bad_unit = True
            elif unit not in text:
                errs.append(f"trace: unit '{unit}' (for {cid}) does not appear in the guide"); bad_unit = True
            out.append({"reference": cid, "unit": unit}); continue
        out.append({"reference": cid, "dropped": dropped})
    missing = [c for c in comps if c not in seen]
    if missing:
        errs.append("trace: no entry for these inventory components: " + ", ".join(missing))
    if bad_unit:
        errs.append("trace: " + allowed_msg)
    return errs, out


def _check_guide(s, item, text, trace, names):
    P = s.P; errs = []; pos = []
    for i, t in enumerate(SECTION_TITLES, 1):
        m = re.search(r"^#{1,6}\s*(\d+\.\s*)?" + re.escape(t) + r"\s*$", text, re.M | re.I)
        if not m:
            errs.append(f"missing section '{i}. {t}' (markdown heading with this exact title)")
        else:
            pos.append(m.start())
    if len(pos) == 7 and pos != sorted(pos):
        errs.append("the 7 sections must be in the order 1 to 7")
    hits = _reference_hits(text, names)
    if hits:
        errs.append("the guide shows names of the reference; rename them by role and glossary identifier, or leave them "
                    "out (they may appear only in the trace): " + ", ".join(hits[:20]))
    inv = load_json(P.w("inventory.json"), {}); cov = load_json(P.w("coverage.json"), {})
    s45 = (section(text, SECTION_TITLES[3], SECTION_TITLES) or "") + (section(text, SECTION_TITLES[4], SECTION_TITLES) or "")
    shared_comps = set(inv.get("shared", []))
    if item == "SHARED":
        if not re.search(r"domain model", section(text, SECTION_TITLES[3], SECTION_TITLES) or "", re.I):
            errs.append("section 4 must start with the \"Domain model\" unit (the models of the glossary entities, from the requirements)")
        e2, tr = _trace_check(P, item, trace, list(inv.get("shared", [])), set(), text, s45, set(), set(),
                              s4=section(text, SECTION_TITLES[3], SECTION_TITLES) or "")
        return errs + e2, tr
    units = set(load_json(P.w("trace", "SHARED.json"), {}).get("units", []))
    for name in re.findall(r"^\s*class\s+(\w+)", "\n".join(re.findall(r"```(?:python)?\n(.*?)```", text, re.S)), re.M):
        if name in units:
            errs.append(f"'{name}' is a SHARED unit: cite it by name with \"see SHARED\", without repeating its signature")
    flagged = no_coverage_flag(P, item)
    s1 = section(text, SECTION_TITLES[0], SECTION_TITLES) or ""
    expected = {k: v for k, v in cov.get("scenarios", {}).items() if feature_of(k) == item}
    if flagged:
        if "no reference coverage" not in s1.lower():
            errs.append("this feature has no reference coverage: section 1 must state 'no reference coverage'")
    else:
        for sid, label in expected.items():
            m = re.search(r"^\s*[-*]\s*" + re.escape(sid) + r"\b[^:\n]*:\s*(covered|partial|not covered)\b", s1, re.M | re.I)
            if not m:
                errs.append(f"section 1 must have a line '- {sid} <scenario name>: {label} ...'")
            elif m.group(1).lower() != label:
                errs.append(f"coverage of {sid} must be '{label}' (computed from the evidence), found '{m.group(1)}'")
    fi = inv.get("features", {}).get(item, {})
    e2, tr = _trace_check(P, item, trace, list(fi.get("components", [])), set(fi.get("covered", [])), text, s45, units, shared_comps,
                          shared_classes=set(inv.get("shared_classes", [])), s4=section(text, SECTION_TITLES[3], SECTION_TITLES) or "")
    return list(dict.fromkeys(errs + e2)), tr


GUIDE_PHASES = ("shared", "check", "synthesis", "review")


def set_guide_phase(P, phase):
    """Written by the edge that opens a step writing guides (the steps run one after the other)."""
    dump_json(P.w("guide_phase.json"), {"phase": phase})


def guide_phase(P):
    ph = load_json(P.w("guide_phase.json"), {}).get("phase")
    return ph if ph in GUIDE_PHASES else "synthesis"


def save_guide(ctx, item, content, trace=None):
    s = Session(ctx); P = s.P
    revising = P.g(f"{item}.md").exists()
    saved = load_json(P.w("trace", f"{item}.json"), {})
    if trace is None and revising:
        trace = saved.get("trace", [])
    phase = guide_phase(P)
    key = item if phase in ("shared", "synthesis") else f"{item}:{phase}"
    names = reference_names(str(P.work), str(P.map))
    content = neutralize_reference_phrases(content or "")
    errs, tr = _check_guide(s, item, content, trace, names)
    with _IO:
        st = load_json(P.w("guide_refusals.json"), {})
        refuse = bool(errs) and st.get(key, 0) < MAX_REFUSALS
        if refuse:
            st[key] = st.get(key, 0) + 1; dump_json(P.w("guide_refusals.json"), st)
    if refuse:
        return "REFUSED (attempt %d of %d). Fix and call save_guide again:\n- " % (st[key], MAX_REFUSALS) + "\n- ".join(errs)
    # The guide file holds only the guide: the developer agent reads all of it. Refusal reasons (which name reference
    # components) go to errors.log, and the out-of-standard status to work/guide_status.json (read by the index).
    text = content
    with _IO:
        status = load_json(P.w("guide_status.json"), {})
        if errs:
            status[item] = {"out_of_standard": True, "revision": revising}
        else:
            status.pop(item, None)
        dump_json(P.w("guide_status.json"), status)
    if errs:
        _log_out_of_standard(P, f"guide {item}" + (" (revision)" if revising else ""), errs)
    write(P.g(f"{item}.md"), text)
    with _IO:
        saves = load_json(P.w("guide_saves.json"), {}); saves.setdefault(item, {})[phase] = True
        dump_json(P.w("guide_saves.json"), saves)
    units = {t["unit"] for t in tr if t.get("unit")}
    if item == "SHARED":   # every unit of SHARED section 4 can be cited by the feature guides, traced or not
        units |= set(_unit_headings(section(text, SECTION_TITLES[3], SECTION_TITLES) or ""))
    dump_json(P.w("trace", f"{item}.json"), {"item": item, "trace": tr, "units": sorted(units)})
    verb = "revised" if revising else "saved"
    return f"guide {verb} for {item} ({ntok(text)} tokens approx.)" + (" (out of standard)" if errs else "")


# --------------------------------------------------------------------------------------------------------------------
# Glossary, profiles and concepts: saved by tool, with checks and up to 3 refusals, so that the model can fix a refused
# reply inside its own node
# --------------------------------------------------------------------------------------------------------------------
GLOSS_LINE = re.compile(r"^\s*[-*]\s*(.+?)\s*→\s*`([^`]+)`\s*(?:\[([a-z ]+)\])?\s*:\s*\S")
GLOSS_KINDS = ("entity", "role", "state", "value", "relation", "query")
CONFIDENCES = ("high", "medium", "low", "no match")


def _norm_name(x):
    return re.sub(r"[\s_\-]", "", str(x)).lower()


def _glossary_ids(P):
    t = read(P.w("glossary.md")) if P.w("glossary.md").exists() else ""
    return [m.group(2) for m in (GLOSS_LINE.match(l) for l in t.splitlines()) if m]


def _refusals(P, key):
    return load_json(P.w("save_refusals.json"), {}).get(key, 0)


def _refuse(P, key, tool, errs):
    with _IO:
        st = load_json(P.w("save_refusals.json"), {}); st[key] = st.get(key, 0) + 1; dump_json(P.w("save_refusals.json"), st)
    return f"REFUSED (attempt {st[key]} of {MAX_REFUSALS}). Fix and call {tool} again:\n- " + "\n- ".join(errs)


def _log_out_of_standard(P, what, errs, prefix=None):
    head = f"{what} {prefix}:" if prefix else f"{what} saved OUT OF STANDARD after {MAX_REFUSALS} refusals:"
    with _IO, open(P.w("errors.log"), "a", encoding="utf-8") as fh:
        fh.write(f"[{datetime.datetime.now().isoformat(timespec='seconds')}] {head} " + "; ".join(errs)[:1500] + "\n")


def _instance_feature(P, kind, code, tool):
    """(feature, None) for the code of a running instance, or (None, refusal). The code comes from the prompt of the
    instance (work/instance_codes.json): a wrong code matches no other instance, and a feature already saved is not
    overwritten. An instance that fails leaves its feature without a file, and the next edge stops the workflow."""
    fid = load_json(P.w("instance_codes.json"), {}).get(kind, {}).get(str(code).strip())
    if fid is None:
        return None, (f"REFUSED: '{code}' is not the code of this request. Call {tool} again with \"feature\" set exactly "
                      "to the code given in the prompt.")
    if P.w(kind, f"{fid}.json").exists():
        return None, f"ERROR: the {kind} of this request ({fid}) are already saved; do not call {tool} again."
    return fid, None


def save_glossary(P, content):
    errs, ids, seen = [], [], set()
    lines = [l for l in (content or "").splitlines() if l.strip()]
    for l in lines:
        if l.lstrip().startswith(("-", "*")):
            m = GLOSS_LINE.match(l)
            if not m:
                errs.append(f"entry not in the format '- <requirement term> → `<Identifier>` [<kind>]: <definition>': '{l.strip()[:100]}'")
                continue
            if (m.group(3) or "").strip() not in GLOSS_KINDS:
                errs.append(f"entry `{m.group(2)}`: give its kind after the identifier, one of [{'] ['.join(GLOSS_KINDS)}]")
            if m.group(2) in seen:
                errs.append(f"identifier `{m.group(2)}` is defined more than once")
            seen.add(m.group(2)); ids.append(m.group(2))
    if not ids:
        errs.append("no glossary entry found (one line per concept: '- <requirement term> → `<Identifier>` [<kind>]: <definition>')")
    if errs and _refusals(P, "glossary") < MAX_REFUSALS:
        return _refuse(P, "glossary", "save_glossary", errs)
    if errs:
        _log_out_of_standard(P, "glossary", errs)
    write(P.w("glossary.md"), "\n".join(lines) + "\n")
    return f"glossary saved ({len(ids)} entries)" + (" (out of standard)" if errs else "")


def save_profiles(P, feature, entities):
    feature, refusal = _instance_feature(P, "profiles", feature, "save_profiles")
    if refusal:
        return refusal
    key = f"profiles:{feature}"
    gl = _glossary_ids(P); by_norm = {_norm_name(i): i for i in gl}
    errs, out, names = [], [], set()
    entities = as_list(entities)
    if not entities:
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
        cont = as_list(e.get("contains", [])) if e.get("contains") is not None else []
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


CONF_RANK = {"high": 3, "medium": 2, "low": 1, "no match": 0}


def merged_profiles(P):
    """The entity profiles of every feature, by entity: {entity: {"features": [...], "profiles": {fid: text},
    "contains": [...]}}, in the order of the requirements, plus a flag when a profile was saved out of standard."""
    out, oos = {}, False
    for f in load_json(P.w("features.json"), {"features": []})["features"]:
        prof = load_json(P.w("profiles", f"{f['id']}.json"))
        if not prof:
            continue
        oos = oos or bool(prof.get("out_of_standard"))
        for e in prof.get("entities", []):
            m = out.setdefault(e["entity"], {"features": [], "profiles": {}, "contains": []})
            m["features"].append(f["id"]); m["profiles"][f["id"]] = e.get("profile", "")
            for y in e.get("contains") or []:
                if y not in m["contains"]:
                    m["contains"].append(y)
    return out, oos


def _norm_conf(x):
    x = re.sub(r"[\s_\-]+", " ", str(x or "")).strip().lower()
    return "no match" if x in ("nomatch", "none", "no match") else x


def choose_models(merged, cands):
    """One model per entity: the best candidate whose model is not the model of an entity it contains, directly or
    through others (field "contains"). The contained entities are decided first. When the best candidate is taken by a
    contained entity and no other candidate fits with medium confidence or more, the entity keeps its best candidate
    (the coverage check then flags the shared model).
    Returns {entity: (model_id, note)}."""
    ranked = {e: [c["model_id"] for c in sorted(cs, key=lambda c: -CONF_RANK.get(c["confidence"], 0)) if c["model_id"] != "no match"]
              for e, cs in cands.items()}
    conf = {}
    for e, cs in cands.items():
        for c in cs:
            conf[(e, c["model_id"])] = max(conf.get((e, c["model_id"]), 0), CONF_RANK.get(c["confidence"], 0))

    def below(x, seen=None):
        seen = set() if seen is None else seen
        for y in merged.get(x, {}).get("contains", []):
            if y not in seen and y != x:
                seen.add(y); below(y, seen)
        return seen
    out, busy = {}, set()

    def decide(x):
        if x in out or x in busy:
            return
        busy.add(x)
        for y in below(x):
            decide(y)
        taken = {out[y][0]: y for y in below(x) if y in out and out[y][0] != "no match"}
        r = ranked.get(x) or []
        # the best candidate, unless a contained entity has it; then the next one, if it fits at least with medium confidence
        pick = r[0] if r and r[0] not in taken else next((m for m in r[1:] if m not in taken and conf.get((x, m), 0) >= 2), None)
        if pick is None:
            out[x] = (r[0], f"shares its model with {taken[r[0]]}, which it contains: no other candidate") if r else ("no match", "")
        else:
            out[x] = (pick, f"its best candidate is the model of {taken[r[0]]}, which it contains" if r and r[0] in taken else "")
        busy.discard(x)
    for e in cands:
        decide(e)
    return out


def save_concepts(P, entities):
    if P.w("concept_map.json").exists():
        return "ERROR: the concepts are already saved; do not call save_concepts again."
    merged, prof_oos = merged_profiles(P)
    if not merged:
        return "ERROR: no saved profiles."
    key = "concepts"
    by_norm = {_norm_name(n): n for n in merged}
    ids, by_name = _catalog_ids(P)
    errs, cands = [], {}
    items = as_list(entities)
    if not items:
        errs.append("entities must be a non-empty list of objects {\"entity\", \"candidates\"}"); items = []
    for i, e in enumerate(items, 1):
        if not isinstance(e, dict):
            errs.append(f"item {i} is not an object"); continue
        name = e.get("entity"); canon = name if name in merged else by_norm.get(_norm_name(name or ""))
        if canon is None:
            errs.append(f"item {i}: entity '{name}' is not one of the entities of the profiles"); continue
        if canon in cands:
            errs.append(f"entity '{canon}' appears more than once"); continue
        cs = as_list(e.get("candidates"))
        if not cs:
            errs.append(f"entity '{canon}': \"candidates\" must be a non-empty list (use model_id \"no match\" if nothing fits)"); cs = []
        fixed = []
        for j, c in enumerate(cs, 1):
            if not isinstance(c, dict):
                errs.append(f"entity '{canon}', candidate {j}: not an object"); continue
            mid, conf = c.get("model_id"), _norm_conf(c.get("confidence"))
            if str(mid or "").strip().lower() in ("no match", "nomatch", "none"):
                mid = "no match"
            if mid == "no match" and conf in ("", "no match"):
                conf = "no match"
            if conf not in CONFIDENCES:
                errs.append(f"entity '{canon}', candidate {j}: \"confidence\" is required, one of {', '.join(CONFIDENCES)}")
            if mid != "no match" and (not isinstance(c.get("evidence"), str) or not c["evidence"].strip()):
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
            fixed.append({"model_id": mid, "evidence": c.get("evidence") or c.get("mismatch") or "",
                          "mismatch": c.get("mismatch", ""), "confidence": conf})
        cands[canon] = fixed
    missing = [n for n in merged if n not in cands]
    if missing:
        errs.append("no item for these entities: " + ", ".join(missing) + " (one item per entity, with the same name)")
    if errs and _refusals(P, key) < MAX_REFUSALS:
        return _refuse(P, key, "save_concepts", errs)
    if errs:
        _log_out_of_standard(P, "concepts", errs)
    for n in merged:
        cands.setdefault(n, [{"model_id": "no match", "evidence": "no candidates were saved for this entity",
                              "mismatch": "", "confidence": "no match"}])
    chosen = choose_models(merged, cands)
    cmap = {n: {"chosen": chosen[n][0], "note": chosen[n][1], "features": merged[n]["features"],
                "contains": merged[n]["contains"], "candidates": cands[n]} for n in merged}
    oos = errs or (["profiles out of standard"] if prof_oos else [])
    dump_json(P.w("concept_map.json"), {"entities": cmap, **({"out_of_standard": oos} if oos else {})})
    for f in load_json(P.w("features.json"))["features"]:
        prof = load_json(P.w("profiles", f"{f['id']}.json"), {"entities": []})
        ents = []
        for e in prof.get("entities", []):
            cm = cmap[e["entity"]]
            cs = sorted(cm["candidates"], key=lambda c: (c["model_id"] != cm["chosen"], -CONF_RANK.get(c["confidence"], 0)))
            ents.append({"entity": e["entity"], "profile": e.get("profile", ""), "contains": e.get("contains", []),
                         "chosen": cm["chosen"], "candidates": cs})
        data = {"feature": f["id"], "entities": ents}
        if oos:
            data["out_of_standard"] = oos
        dump_json(P.w("concepts", f"{f['id']}.json"), data)
    adj = [f"{n} → {cmap[n]['chosen'].split('#')[-1]}" for n in cmap if cmap[n]["note"]]
    return f"concepts saved ({len(cmap)} entities)" + (" (out of standard)" if errs else "") + \
        (f"; changed by the contains rule: {', '.join(adj)}" if adj else "")


def save_conflicts(P, conflicts):
    if P.w("conflicts.json").exists():
        return "ERROR: the conflicts are already saved; do not call save_conflicts again."
    feats = {f["id"] for f in load_json(P.w("features.json"), {"features": []})["features"]} | {"SHARED"}
    items = as_list(conflicts)
    if items is None:
        items = []
    errs, out = [], []
    for i, c in enumerate(items, 1):
        if not isinstance(c, dict):
            errs.append(f"conflict {i} is not an object"); continue
        fs = [str(x).strip() for x in (as_list(c.get("features")) or [])]
        bad = [x for x in fs if x not in feats]
        if not fs or bad:
            errs.append(f"conflict {i}: \"features\" must list \"SHARED\" or feature ids of the requirements" + (f" (unknown: {', '.join(bad)})" if bad else ""))
        for k in ("entity", "conflict", "resolution"):
            if not str(c.get(k) or "").strip():
                errs.append(f"conflict {i}: missing \"{k}\"")
        out.append({"features": fs, "entity": c.get("entity", ""), "conflict": c.get("conflict", ""), "resolution": c.get("resolution", "")})
    if errs and _refusals(P, "conflicts") < MAX_REFUSALS:
        return _refuse(P, "conflicts", "save_conflicts", errs)
    if errs:
        _log_out_of_standard(P, "conflicts", errs)
    dump_json(P.w("conflicts.json"), {"conflicts": out})
    return f"conflicts saved ({len(out)})"
