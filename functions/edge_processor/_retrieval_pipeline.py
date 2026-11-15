"""Deterministic steps between the LLM nodes of the retrieval workflow (yaml_instance/retrieval_mapping.yaml).

Paths come from the ChatDev session (graph_directory). Everything lives in <session>/retrieval/.
"""
import collections
import hashlib
import json
import math
import os
import re
import secrets
import stat
from pathlib import Path

import networkx as nx

from functions.edge_processor._retrieval_prompts import (CONF_RANK, EVIDENCE_PARTS, ID_RE, evidence_texts,
                                                         parse_requirements, section)

MARKERS = ("[covered]", "[not covered]", "[not verified]")


# --------------------------------------------------------------------------------------------------------------------
# Paths and files
# --------------------------------------------------------------------------------------------------------------------
class Paths:
    """Folders of one execution: <graph_directory>/retrieval/{repo,map,work,guide}."""

    def __init__(self, ctx):
        gd = (ctx or {}).get("graph_directory")
        if not gd:
            raise RuntimeError("graph_directory missing from the ChatDev context")
        self.vars = dict((ctx or {}).get("vars") or {})
        self.root = Path(gd) / "retrieval"
        self.repo = self.root / "repo"
        self.map = self.root / "map"
        self.work = self.root / "work"
        self.guide = self.root / "guide"
        for d in (self.map, self.work, self.guide):
            d.mkdir(parents=True, exist_ok=True)

    def w(self, *parts):
        p = self.work.joinpath(*parts)
        p.parent.mkdir(parents=True, exist_ok=True)
        return p

    def g(self, *parts):
        p = self.guide.joinpath(*parts)
        p.parent.mkdir(parents=True, exist_ok=True)
        return p

    def selection(self):
        """The reference chosen by the candidate step (D): candidate/selection.json, with url, commit and backend_root."""
        if not hasattr(self, "_selection"):
            p = self.root / "candidate" / "selection.json"
            sel = load_json(p)
            missing = [k for k in ("url", "commit", "backend_root") if not (sel or {}).get(k)]
            if missing:
                raise RuntimeError(f"{p} is missing or lacks {', '.join(missing)}; the candidate step (D) must run first")
            self._selection = sel
        return self._selection

    def backend(self):
        return self.repo / self.selection()["backend_root"]


def load_json(p, default=None):
    try:
        return json.load(open(p, encoding="utf-8"))
    except Exception:
        return default


def dump_json(p, obj):
    Path(p).parent.mkdir(parents=True, exist_ok=True)
    json.dump(obj, open(p, "w", encoding="utf-8"), indent=1, ensure_ascii=False)


def read(p):
    return open(p, encoding="utf-8").read()


def write(p, text):
    Path(p).parent.mkdir(parents=True, exist_ok=True)
    open(p, "w", encoding="utf-8").write(text)


def feature_of(scenario_id):
    return scenario_id.split(".")[0]


def require_evidence(P):
    """Check, before the inventory, that the explorer saved an evidence for every scenario."""
    missing = [x["scenario"] for x in load_json(P.w("explorer_list.json"), []) if not P.w("evidence", f"{x['scenario']}.md").exists()]
    if missing:
        raise RuntimeError(f"Retrieval Explorer did not save the evidence of {', '.join(missing)} (tool save_evidence); see work/tool_log.jsonl")


def require_saved(P, folder, node, tool):
    """Check, before the next step, that the previous map saved a file for every feature."""
    feats = [f["id"] for f in load_json(P.w("features.json"))["features"]]
    missing = [fid for fid in feats if not P.w(folder, f"{fid}.json").exists()]
    if missing:
        raise RuntimeError(f"{node} did not save {folder} for {', '.join(missing)} (tool {tool}); see work/tool_log.jsonl")
    return feats


def instance_codes(P, kind):
    """One random code per feature for the instances of one map (kind "profiles" or "concepts"), saved in
    work/instance_codes.json. Each prompt carries only its own code, and the save tool takes the code to know which
    feature it is saving: a code the model gets wrong matches no other instance and is refused."""
    feats = [f["id"] for f in load_json(P.w("features.json"))["features"]]
    codes = {fid: f"{fid}-{secrets.token_hex(3)}" for fid in feats}
    allc = load_json(P.w("instance_codes.json"), {})
    allc[kind] = {code: fid for fid, code in codes.items()}
    dump_json(P.w("instance_codes.json"), allc)
    return codes


# --------------------------------------------------------------------------------------------------------------------
# Requirements
# --------------------------------------------------------------------------------------------------------------------
def prepare_requirements(P, task_text):
    write(P.w("requirements.md"), task_text)
    intro, feats = parse_requirements(task_text)
    if not feats:
        raise RuntimeError("no ```gherkin block with 'Feature: RFxx - title' found in the task")
    dump_json(P.w("features.json"), {"intro": intro, "features": feats})
    return feats


# --------------------------------------------------------------------------------------------------------------------
# Glossary merge and feature context
# --------------------------------------------------------------------------------------------------------------------
GLOSSARY_REF = " — in the reference: "


def merge_glossary(P):
    """Adds to each glossary line the model chosen for the entity (work/concept_map.json, one model per entity)."""
    gl = read(P.w("glossary.md")).rstrip()
    cmap = load_json(P.w("concept_map.json"), {"entities": {}})["entities"]; ref = {}
    for ent, m in cmap.items():
        ch = m.get("chosen")
        if ch and ch != "no match":
            conf = next((c["confidence"] for c in m.get("candidates", []) if c["model_id"] == ch), "")
            ref[ent] = f"{ch.split('#')[-1]} ({conf})" if conf else ch.split("#")[-1]
    lines = []
    for ln in gl.splitlines():
        m = re.search(r"`([A-Za-z0-9_]+)`", ln)
        if m and m.group(1) in ref:
            ln += GLOSSARY_REF + ref[m.group(1)]
        lines.append(ln)
    write(P.w("glossary.md"), "\n".join(lines) + "\n")
    return len(ref)


_MAP_CACHE = {}


def _map(map_dir):
    key = str(map_dir)
    if key not in _MAP_CACHE:
        M = lambda f: json.load(open(os.path.join(map_dir, f), encoding="utf-8"))
        _MAP_CACHE[key] = {"T": M("tree.json"), "G": M("graph.json"), "FL": M("framework_links.json"),
                           "R": M("routes.json"), "S": M("schema.json"), "MC": M("models.json")}
    return _MAP_CACHE[key]


def feature_context(map_dir, root, mp, out_md, topk=25, L=8000):
    """Context of one feature: personalized PageRank on the mapped models divided by the global PageRank, restricted to
    what an HTTP request reaches, entry points by ORM use on the mapped tables, routes and declared dependencies."""
    m = _map(map_dir); T, G, FL, R, MC, S = m["T"], m["G"], m["FL"], m["R"], m["MC"], m["S"]
    U = nx.Graph()
    for e in G["edges"]:
        if e["evidence"] in ("direct", "bound"):
            U.add_edge(e["from"], e["to"])
    for e in FL["edges"]:
        if not e["from"].startswith(("settings:", "signal:")) and "#" in e["to"]:
            U.add_edge(e["from"], e["to"])
    for cid, c in T["classes"].items():
        for f in c["methods"]:
            U.add_edge(cid, f)
    U.remove_nodes_from([n for n in list(U) if n.endswith("#<module>")])
    seeds = sorted({c["model_id"] for e in mp["entities"] for c in e["candidates"] if c.get("confidence") in ("high", "medium") and c["model_id"] in U})
    glob = nx.pagerank(U, alpha=0.85)
    ppr = nx.pagerank(U, alpha=0.85, personalization={s: 1.0 for s in seeds}) if seeds else dict(glob)

    def comp(n):
        if "#" not in n:
            return n
        p, q = n.split("#", 1); return f"{p}#{q.split('.')[0]}"
    cp, cg = collections.Counter(), collections.Counter()
    for n, v in ppr.items():
        cp[comp(n)] += v; cg[comp(n)] += glob[n]
    D = nx.DiGraph()
    for e in G["edges"]:
        if e["evidence"] in ("direct", "bound"):
            D.add_edge(e["from"], e["to"])
    for e in FL["edges"]:
        if "#" in e["from"] and "#" in e["to"]:
            D.add_edge(e["from"], e["to"])
    for cid, c in T["classes"].items():
        for f in c["methods"]:
            D.add_edge(cid, f); D.add_edge(f, cid)
    starts = {f["symbol"]["qualifiedName"] for f in R["facts"]}
    reach = set()
    for s0 in starts:
        if s0 in D and s0 not in reach:
            reach |= nx.descendants(D, s0) | {s0}
    MODELS = set(MC)
    allowed = {comp(n) for n in reach} | MODELS
    lift = {k: cp[k] / cg[k] for k in cp if (k in T["classes"] or k in T["functions"]) and k in allowed}
    ranked = sorted(lift, key=lambda k: -lift[k])

    def sig(cid):
        if cid in T["classes"]:
            c = T["classes"][cid]; out = c["decorators"] + [c["header"]] + ["    " + a["text"] for a in c["attributes"][:12]]
            for f in c["methods"]:
                F = T["functions"][f]; out += ["    " + d for d in F["decorators"]] + [f"    {F['header']} ..."]
            return "\n".join(out)
        F = T["functions"][cid]; return "\n".join(F["decorators"] + [f"{F['header']} ..."])
    seed_tables = {MC[s]["db_table"] for s in seeds if s in MC and MC[s].get("db_table")}
    seed_names = {MC[s]["name"] + ".objects" for s in seeds if s in MC}
    route_comps = {comp(f["symbol"]["qualifiedName"]) for f in R["facts"]}
    use_tot, use_seed = collections.Counter(), collections.Counter()
    for f in S["facts"]:
        c = comp(f["symbol"]["qualifiedName"])
        if c not in route_comps or f["channel"] == "*":
            continue
        use_tot[c] += 1
        if f["channel"] in seed_tables or f["channel"] in seed_names:
            use_seed[c] += 1
    ranked_entry = sorted([c for c in use_seed], key=lambda c: -(use_seed[c] / use_tot[c]) * math.log(1 + use_seed[c]))

    def layer(c):  # the first two folders of the file: separates parallel view layers of the same models
        return "/".join(c.split("#")[0].split("/")[:2])
    entry = []
    for lay in dict.fromkeys(layer(c) for c in ranked_entry):
        entry += [c for c in ranked_entry if layer(c) == lay][:2]
    entry = sorted(set(entry), key=ranked_entry.index)
    entry += [c for c in ranked_entry if c not in entry][:max(0, 10 - len(entry))]
    parts = ["# Feature context", "", "## (a) Concept mapping from the requirement to the reference (by structure; to be confirmed by exploration)"]
    for e in mp["entities"]:
        cands = "; ".join(f"{c.get('model_id','?').split('#')[-1]} [{c.get('confidence')}] — {c.get('evidence','')[:160]}" + (f" | differs: {c.get('mismatch','')[:120]}" if c.get('mismatch') else "") for c in e["candidates"][:2]) or "no match"
        parts.append(f"- {e['entity'][:80]} → {cands}")
    parts += ["", "## (b) Entry points: route handlers that operate most on these models"]
    body = []
    for k in entry:
        body.append(f"### {k}  (ORM uses on the mapped tables: {use_seed[k]}/{use_tot[k]})\n```python\n{sig(k)}\n```")
    body.append(f"\n## (c) Components most linked to the feature in the graph (top {topk}; path and signature)")
    for k in [r for r in ranked if r not in entry][:topk]:
        body.append(f"### {k}\n```python\n{sig(k)}\n```")
    handlers = set(ranked[:topk]) | set(entry)
    routes = sorted({f"{f['method']:6} {f['channel']} -> {f['symbol']['qualifiedName']}" for f in R["facts"]
                     if comp(f["symbol"]["qualifiedName"]) in handlers and "(?P<" not in f["channel"] and "^" not in f["channel"]})
    deps = []
    pp = os.path.join(root, "pyproject.toml")
    if os.path.exists(pp):
        mm = re.search(r"^dependencies\s*=\s*\[(.*?)^\]", open(pp, encoding="utf-8").read(), re.S | re.M)
        if mm:
            deps = re.findall(r'"([^"]+)"', mm.group(1))
    tail = ["", "## (d) Routes whose handlers are among these components"] + (routes[:40] or ["(none)"]) + ["", "## (e) Declared dependencies (pyproject.toml)", ", ".join(deps)]
    text = "\n".join(parts)
    for b in body:
        if (len(text) + len(b) + len("\n".join(tail))) // 4 > L:
            break
        text += "\n" + b
    text += "\n" + "\n".join(tail)
    write(out_md, text)
    return {"seeds": len(seeds), "tokens": len(text) // 4}


# --------------------------------------------------------------------------------------------------------------------
# Inventory and coverage
# --------------------------------------------------------------------------------------------------------------------
def _gloss_terms(P):
    gl = read(P.w("glossary.md")) if P.w("glossary.md").exists() else ""
    terms = {}
    for ln in gl.splitlines():
        m = re.match(r"^\s*[-*]\s*(.+?)\s*→\s*`([A-Za-z0-9_]+)`", ln)
        if m:
            terms.setdefault(m.group(2), set()).update({m.group(1).split("(")[0].strip().lower(), m.group(2).lower()})
    return terms


def _names(text, ts):
    return any(len(x) >= 3 and re.search(r"\b" + re.escape(x) + r"s?\b", text.lower()) for x in ts)


def _check_contains(P, f, cov):
    """'covered' becomes 'partial' when the scenario title names an entity X that contains Y (field "contains") and X and Y
    have the same best-candidate model: the mapping may have collapsed two concepts into one model."""
    terms = _gloss_terms(P)
    mp = load_json(P.w("concepts", f"{f['id']}.json"), {"entities": []}); best = {}
    for e in mp.get("entities", []):
        if "#" in str(e.get("chosen", "")):
            best[e["entity"]] = e["chosen"]
            continue
        cs = [c for c in e.get("candidates", []) if "#" in str(c.get("model_id", ""))]
        if cs:
            best[e["entity"]] = max(cs, key=lambda c: CONF_RANK.get(c.get("confidence"), 0))["model_id"]
    pairs = {(e["entity"], y) for e in mp.get("entities", []) for y in (e.get("contains") or [])}
    flagged = {x: y for x, y in pairs if x in best and y in best and best[x] == best[y]}
    for s in f["scenarios"]:
        title = s["text"].strip().splitlines()[0]
        hit = sorted(x for x in flagged if _names(title, terms.get(x, {x.lower()})))
        if cov["scenarios"].get(s["id"]) == "covered" and hit:
            cov["scenarios"][s["id"]] = "partial"
            cov.setdefault("downgraded", {})[s["id"]] = "; ".join(
                f"{x} contains {flagged[x]} in the requirements, and both were mapped to {best[x].split('#')[-1]}" for x in hit)


def _class_of(cid):
    path, _, name = cid.partition("#")
    return f"{path}#{name.split('.')[0]}" if name else cid


def inventory(P):
    data = load_json(P.w("features.json")); inv = {"features": {}, "shared": []}; cov = {"scenarios": {}, "no_coverage": []}
    roles = {}
    work = str(P.work)
    for f in data["features"]:
        comps, covered, rule = set(), set(), set()
        for sid, t in evidence_texts(work, f["id"]).items():
            cs = section(t, "Components", EVIDENCE_PARTS) or ""
            for blk in re.split(r"\n(?=\s*[-*#])", cs):
                if re.search(r"@\w|permission_classes|def validate|def has_permission|def has_object_permission", blk):
                    rule.update(ID_RE.findall(blk))
            for ln in cs.splitlines():
                m = ID_RE.search(ln)
                if m and ln.lstrip().startswith(("-", "*", "#")):
                    comps.add(m.group(1))
                    roles.setdefault(m.group(1), re.split(r"\s[—–-]\s", ln, maxsplit=1)[-1].strip()[:160])
            tr = section(t, "Traceability", EVIDENCE_PARTS) or ""
            marks = []
            for ln in tr.splitlines():
                ln = ln.strip()
                if not ln.startswith(("-", "*")):
                    continue
                ids = ID_RE.findall(ln); comps.update(ids)
                mk = next((m for m in MARKERS if ln.endswith(m)), None); marks.append(mk)
                if mk == "[covered]":
                    covered.update(ids)
            if marks and all(m == "[covered]" for m in marks):
                label = "covered"
            elif not marks or all(m == "[not covered]" for m in marks):
                label = "not covered"
            else:
                label = "partial"
            # RFxx.0 (rules of the description) feeds the inventory, but section 1 lists only the scenarios
            if sid.endswith(".0"):
                cov.setdefault("description", {})[sid] = label
            else:
                cov["scenarios"][sid] = label
        inv["features"][f["id"]] = {"components": sorted(comps), "covered": sorted(covered), "rule": sorted(rule & covered)}
        _check_contains(P, f, cov)
        if P.w("no_coverage", f"{f['id']}.flag").exists():
            cov["no_coverage"].append(f["id"])
    count = {}
    for fid, d in inv["features"].items():
        for c in d["components"]:
            count.setdefault(c, set()).add(fid)
    inv["shared"] = sorted(c for c, fs in count.items() if len(fs) >= 2)
    # Classes used by two or more features, also when one feature cites the class and another one of its methods
    # (path#Class vs path#Class.method): a component of such a class may be covered by a SHARED unit in a feature guide.
    by_class = {}
    for c, fs in count.items():
        by_class.setdefault(_class_of(c), set()).update(fs)
    inv["shared_classes"] = sorted(k for k, fs in by_class.items() if len(fs) >= 2)
    inv["roles"] = roles
    dump_json(P.w("inventory.json"), inv); dump_json(P.w("coverage.json"), cov)
    return {k: len(v["components"]) for k, v in inv["features"].items()}, len(inv["shared"]), cov


# --------------------------------------------------------------------------------------------------------------------
# Index, read-only guides and checksums
# --------------------------------------------------------------------------------------------------------------------
def finalize(P):
    data = load_json(P.w("features.json")); cov = load_json(P.w("coverage.json"), {"scenarios": {}, "no_coverage": []})
    gl = "\n".join(ln.split(GLOSSARY_REF)[0] for ln in read(P.w("glossary.md")).splitlines())
    lines = ["# Guide index", "", "## Glossary", gl.strip(), "", "## Guides", "- SHARED — Shared units and domain model — read first"]
    missing, out_std = [], []
    status = load_json(P.w("guide_status.json"), {})   # written by save_guide; the guide file carries no marker
    for f in data["features"]:
        fid = f["id"]; p = P.g(f"{fid}.md")
        if fid in cov["no_coverage"]:
            c = "no reference coverage"
        else:
            c = ", ".join(f"{sid} {lab}" for sid, lab in cov["scenarios"].items() if feature_of(sid) == fid)
        flag = ""
        if not p.exists():
            flag = " [NO GUIDE]"; missing.append(fid)
        elif read(p).startswith("<!-- OUT OF STANDARD") or status.get(fid, {}).get("out_of_standard"):
            flag = " [out of standard]"; out_std.append(fid)
        lines.append(f"- {fid} — {f['title']} — coverage: {c}{flag}")
    write(P.g("index.md"), "\n".join(lines) + "\n")
    sums = {}
    for fn in sorted(os.listdir(P.guide)):
        sums[fn] = hashlib.sha256(open(P.guide / fn, "rb").read()).hexdigest()
    dump_json(P.w("guide_checksums.json"), sums)
    for fn in os.listdir(P.guide):
        os.chmod(P.guide / fn, stat.S_IREAD | stat.S_IRGRP | stat.S_IROTH)
    if not P.g("SHARED.md").exists():
        missing.insert(0, "SHARED")
    return {"guides": sorted(sums), "missing": missing, "out_of_standard": out_std}
