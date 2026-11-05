"""Prompts of the retrieval workflow (yaml_instance/retrieval_mapping.yaml).

Each prompt is a fixed template with <<NAME>> markers. The functions below fill the markers with data read from
WareHouse/<session>/retrieval/ (work/ and map/). Nothing else is added to the text.
"""
import json
import os
import re

# --------------------------------------------------------------------------------------------------------------------
# Templates
# --------------------------------------------------------------------------------------------------------------------
GLOSSARY = """You define, once for the whole execution, the English code identifier of every domain concept of the requirements below. Developer agents will build ONE system from many guides; every guide must use these same names.

Rules:
- One entry per domain concept (entities, roles, statuses, relations, important value sets). Use the requirement's own words to choose names; create a name only where the requirements give none.
- Identifier: CamelCase for entities, and the exact values the requirements give for value sets.
- Format of each entry, one per line:
  - <requirement term> → `<Identifier>`: <one-line definition from the requirements>
- No other content.

Save the glossary with the tool save_glossary {"content": "<the glossary>"} — it checks the format and may refuse with the reasons; fix and call again. Then reply only "glossary saved".

# Requirements
<<REQUIREMENTS_INTRO>>

<<REQUIREMENTS_GHERKIN>>
"""

CONCEPT_PROFILES = """You describe the domain entities that feature <<FEATURE_ID>> needs, as the requirements define them. A later step compares these profiles with the data models of a reference repository, so describe structure: attributes, relations and operations.

List every domain entity this feature needs, using the glossary identifiers as entity names. For each, write its expected profile: attributes, relations (to which entities, one or many) and the operations the scenarios perform on it. Profile each entity on its own, even when the requirements or the glossary describe several entities with one umbrella term: its own attributes, what it contains or belongs to, and the operations on it.
In "contains", list the entities that, according to the requirements, this entity contains (its parts or children); leave it empty if the requirements say it contains none.

Save the profiles with the tool save_profiles, with these arguments:
{"feature": "<<FEATURE_ID>>", "entities": [{"entity": "<glossary identifier>", "profile": "...", "contains": ["<glossary identifier>", ...]}]}
The tool checks them and may refuse with the reasons; fix and call again. Then reply only "profiles saved for <<FEATURE_ID>>".

# Glossary
<<GLOSSARY>>

# Requirement context
<<REQUIREMENTS_INTRO>>

# Feature
<<FEATURE_GHERKIN>>
"""

CONCEPT_MATCHING = """You map the domain entities of feature <<FEATURE_ID>> to the data models of a reference repository (Django). You do NOT match by name: the reference may use different words for the same concept, and may split or merge concepts differently from the requirements. You match by structure.

The entity profiles below come from the requirements. For each entity, find the model(s) in the catalog whose fields and relations best fit the profile, including link models (a model with two foreign keys connecting two others). Give the evidence (which fields/relations match and which do not). Confidence: high / medium / low. If nothing fits, use model_id "no match" with confidence "no match" and say why. When one model is the best fit for several entities, check for each of them whether a different model fits its own profile (its relations and the operations on it) and list that model as a candidate too, with its evidence.

Save the result with the tool save_concepts, with these arguments, with one item per entity profile below:
{"feature": "<<FEATURE_ID>>", "entities": [{"entity": "<entity name, as in the profiles>", "candidates": [{"model_id": "path#Class", "evidence": "...", "mismatch": "...", "confidence": "high|medium|low|no match"}]}]}
The tool checks them and may refuse with the reasons; fix and call again. Then reply only "concepts saved for <<FEATURE_ID>>".

# Entity profiles (from the requirements)
<<ENTITY_PROFILES>>

# Model catalog of the reference (one line per model: Name [file] (bases) [abstract] [proxy]: field:type->target, ...; [abstract] and [proxy] appear only when they apply)
<<MODEL_CATALOG>>
"""

EXPLORER = """# SYSTEM
You explore a reference repository (Django/DRF backend) to collect evidence for ONE scenario of a feature. You do not write or run code.

## Tools (call them as function tools; every exploration tool needs the argument "scenario": "<<SCENARIO_ID>>")
Exploration tools (at most <<EXPLORATION_CAP>> calls for this scenario; the tools enforce the limit):
- list_models {"scenario": "...", "text": optional filter} — model catalog; the filter matches any part of a line (model name, field name, field type or relation target).
- list_repository_structure {"scenario": "...", "path": optional prefix}
- search_keyword_include_code {"scenario": "...", "keyword_or_code": "...", "query_intent": "..."} — literal, case-insensitive search.
- view_file_content {"scenario": "...", "file_path": "relative/path"}
- view_class_details {"scenario": "...", "class_id": "path/file.py#Class"} — source with decorators + what it uses / who uses it.
- view_function_details {"scenario": "...", "function_id": "path/file.py#func" or "path/file.py#Class.method"}
- find_references / find_dependencies {"scenario": "...", "symbol_id": "..."} — callers / callees, framework links, references by name.
- list_routes {"scenario": "...", "pattern": "text"} — HTTP routes whose path or handler contains the text.
- orm_usage {"scenario": "...", "symbol_prefix": "path/file.py#Class", "table": "text"}
Evidence tools (not counted):
- read_evidence {"scenario": "<<SCENARIO_ID>>"} — summary of the evidence already saved for other scenarios of <<FEATURE_ID>>; add "other_scenario": "RFxx.n" to read one in full.
- save_evidence {"scenario": "<<SCENARIO_ID>>", "content": "<the evidence, in the format below>"} — saves your evidence. It checks the format and may refuse with the reason; fix and call again.

## Rules
- Use ONLY these tools to look at the repository. Start with read_evidence, then from the feature context below (computed from the repository graph). Prefer following the graph (view_* show who uses / what is used; find_references / find_dependencies) over keyword search. Do not repeat what earlier evidence already established.
- Concepts by structure, not by word: before marking a step [not covered], check the concept mapping and structural traces (list_models with a field/relation, orm_usage on the mapped tables, the classes that use the mapped models).
- Evidence rule: state only behavior a tool output showed you.
- Read what you cite: every component id (path#Name) on a [covered] line, and every permission class or decorator named on it, must have been opened with view_class_details, view_function_details or view_file_content in this run; save_evidence refuses lines that cite components never opened. Do not infer a rule from a name.
- A [not covered] line cites the calls that searched for the behavior ("call N"). Before concluding that the reference lacks a rule, look where rules usually live: decorators, permission classes, base classes, serializer validation and other view layers that serve the same operations.
- The reference may have more than one view layer for the same operations; record which layer applies the scenario's rules.
- Errors: before stating what response an unhandled exception produces, check how the base view class handles exceptions; if no tool output showed it, say only that the exception is not handled locally.
- Stop when every Gherkin step of the scenario is resolved ([covered] with the component and call that showed it, or [not covered] after the structural check), or when the tools report the limit.

## Evidence format (English, markdown, these five headings)
## 1. Traceability
One bullet per Gherkin step of the scenario (<<SCENARIO_STEPS>> steps), in order: the step, the reference component id(s) (path#Name) and the call number that showed it, ending with exactly one marker: [covered], [not covered] or [not verified].
## 2. Components
For each confirmed component: id (path#Name) — one-line role — and its signature as seen (class header with bases, field declarations, method headers with decorators, bodies replaced by "...").
## 3. Flow
How the components communicate in this scenario (route → permission → view → serializer → model/save → tasks/signals).
## 4. Differences and pitfalls
Where the reference differs from the scenario, and pitfalls seen in the code (including how errors are handled, only if a tool output showed it).
## 5. Not verified
One line.

When save_evidence answers "evidence saved", reply only "evidence saved for <<SCENARIO_ID>>".

# USER
## Feature <<FEATURE_ID>> - <<FEATURE_TITLE>>
<<FEATURE_GHERKIN>>

## YOUR SCENARIO
<<SCENARIO_TEXT>>

## Feature context (computed from the repository map)
<<FEATURE_CONTEXT>>
"""

SYNTH_RULES = """## Noise rules
1. One family of views per role: when the reference has two view layers for the same operations, describe the layer whose components carry the rules of the [covered] steps (marked [carries a rule] in the inventory); only on a tie, the one used in more Traceability lines. A component marked [supports a covered step] is described in section 4 or 5, never only in section 7. Mention the other layer in section 7 only when it behaves differently.
2. Fields and decorators only when they matter to the feature: fields cited in the Gherkin, in a validation or in the flow; decorators that carry behavior (permission, transaction, task). Leave out cache, documentation and webhook decorators.
3. Each difference appears once: section 1 gives the label and half a sentence; the detail goes only in section 7; steps refer to it.
4. No "not verified" lists in the guide.
5. A component is out of scope only if it is on no call path of the feature's scenarios (route, permission, view, serializer, model, task, signal); then leave it out with the reason "not required by the requirement". Components on a call path stay.
6. Only pitfalls that someone following the pattern would reproduce.
7. Libraries: Django and Django REST Framework with the features the flows use (ORM queries, transactions, serializers, permissions, views), plus every other library whose use the evidence shows.
8. Error handling only if the evidence shows it. Do not state the response an exception produces unless the evidence shows how the base view handles it.
9. The structural pattern always has a routes unit, linking the reference routes to what the feature needs.
10. Section 7 covers both directions: what the feature requires that the reference does not do, and rules or restrictions the reference applies that the feature does not ask for (a developer copying the pattern would reproduce them).
11. Absence claims: state that the reference lacks a rule, a behavior or a route only when the evidence supports it (a [not covered] Traceability line, a difference recorded in the evidence, or a list_routes search shown in the evidence). If evidence of different scenarios disagrees, the one that cites the component's code wins.
## Never include function bodies, whole files, code examples or the reference's real file paths. Keep framework names (base classes, decorators, DRF method names). Domain names use the glossary identifiers; mark the reference name in parentheses after the identifier, in the form "<Identifier> (reference: <ReferenceName>)"."""

GUIDE_FORMAT = """## Guide format (English markdown, exactly these 7 headings, in this order)
## 1. Feature objective and coverage
## 2. Libraries and their roles
## 3. Structural pattern
## 4. Core components
## 5. Call flow
## 6. Implementation steps
## 7. Differences and pitfalls
Section 4: components nested under the units of section 3, each with a one-line role and its signature without body as a Python code block (class header with bases; field declarations; method headers with decorators followed by "..."). Section 6: numbered steps citing units/components; this is the only place to say what to add for what the reference does not cover. If you leave an inventory component out, add at the end of section 7 one line: "Components outside the guide: <ReferenceName> (<concrete reason>); ...". A component that supports a [covered] step cannot be left out and is described in section 4 or 5."""

SHARED = """You write ONE guide, SHARED, describing the units that more than one feature uses, at the same depth as a feature guide, so that the feature guides can refer to it instead of repeating. Developer agents read SHARED first. Use only the material below, and state only what it supports.

Section 1 of SHARED: what these shared units are for, and which features use them (no coverage lines). Section 6: the order in which to build the shared units. Describe the behavior of base classes only if the evidence shows it.

<<GUIDE_FORMAT>>

<<SYNTH_RULES>>

Save with the tool save_guide {"item": "SHARED", "content": "<the guide>"} — it checks the format and may refuse with the reasons; fix and call again. Then reply only "guide saved for SHARED".

# Glossary
<<GLOSSARY>>

# Shared components (in the inventories of two or more features)
<<SHARED_COMPONENTS>>

# Evidence excerpts about them
<<EVIDENCE_EXCERPTS>>
"""

SYNTHESIS = """You write the implementation guide of feature <<FEATURE_ID>> for a developer agent that will implement this feature in a NEW Django + DRF backend (HTTP API, no UI) and cannot open the reference repository. The guide is a STRUCTURAL EXAMPLE taken from the reference. Use only the material below, and state only what it supports.

Rules for this synthesis:
- Start from the reference: sections 3, 4 and 5 describe the reference's solution, with one flow per scenario the reference covers. Do not invent components the reference does not have in sections 3–5; what the feature needs beyond the reference goes as steps in section 6 and as differences in section 7.
- Inventory: every component of the inventory appears in the guide (with its reference name, as "(reference: <ReferenceName>)") or is listed in the "Components outside the guide" line with a concrete reason. Components marked [shared] are cited by name with "see SHARED", without repeating the signature. Components marked [supports a covered step] cannot be left out.
- <<COVERAGE_INSTRUCTIONS>><<ALTERNATIVES>>

<<GUIDE_FORMAT>>

<<SYNTH_RULES>>

Save with the tool save_guide {"item": "<<FEATURE_ID>>", "content": "<the guide>"} — it checks the format and may refuse with the reasons; fix and call again. Then reply only "guide saved for <<FEATURE_ID>>".

# Glossary
<<GLOSSARY>>

# Feature <<FEATURE_ID>> - <<FEATURE_TITLE>>
<<FEATURE_GHERKIN>>

# Inventory of confirmed components
<<INVENTORY>>

# SHARED guide (already written)
<<SHARED_GUIDE>>

# Evidence per scenario
<<EVIDENCE>>

# From the feature context: routes and declared dependencies (the route list covers only the highest-ranked components; a route missing from it may still exist)
<<ROUTES_AND_DEPENDENCIES>>
"""

# Sub-templates used to build <<COVERAGE_INSTRUCTIONS>> and <<ALTERNATIVES>> of SYNTHESIS
COVERAGE_LABELS = """Coverage labels (computed from the evidence; copy them exactly, one line per scenario in section 1, adding only a half-sentence reason for partial / not covered):
<<LABELS>>
Format of each line: "- <scenario id> <scenario name>: <label> — <reason>".
For a scenario marked [lowered by the inventory check] (the marker is for you; do not copy it into the guide): its central concept may have been mapped to a reference model that also stands for another concept of the feature. Write your own half-sentence reason, and do not describe that concept as present in the reference unless the evidence shows a model of its own."""

COVERAGE_NONE = "This feature is confirmed as having NO REFERENCE COVERAGE. Write the short guide: section 1 states 'no reference coverage' and which concepts had no counterpart; sections 3 to 5 only point to the SHARED units the feature uses, with no invented pattern; section 6 gives the steps from the requirement; section 7 the warnings."

ALTERNATIVES = """
- Alternatives in the reference: the concept mapping kept the models below as lower-ranked candidates for entities that share one model, and no evidence explored them. In section 7, add one bullet per model: "Alternative in the reference: <ReferenceName> — <what its catalog line shows that matters to the feature: fields, relations, value sets> — <why the guide uses the other model>". State only what the catalog line shows; do not describe behavior.
<<ALTERNATIVE_LINES>>"""


def fill(template, **values):
    """Replace each <<NAME>> by values[NAME]. A marker without a value is an error (nothing is left unfilled)."""
    out = template
    for k, v in values.items():
        out = out.replace(f"<<{k}>>", v)
    left = re.findall(r"<<([A-Z_]+)>>", out)
    if left:
        raise ValueError(f"unfilled prompt markers: {sorted(set(left))}")
    return out


# --------------------------------------------------------------------------------------------------------------------
# Data helpers
# --------------------------------------------------------------------------------------------------------------------
EVIDENCE_PARTS = ["Traceability", "Components", "Flow", "Differences and pitfalls", "Not verified"]
ID_RE = re.compile(r"([\w/]+\.py#[A-Za-z_][\w.]*)")
STEP_RE = re.compile(r"^\s*(Given|When|Then|And|But)\b", re.M)
CONF_RANK = {"high": 3, "medium": 2, "low": 1, "no match": 0}


def parse_requirements(text):
    """(intro, features): features = [{id, title, gherkin, scenarios: [{id, title, text, steps}]}]."""
    intro = text.split("```gherkin")[0].strip()
    feats = []
    for block in re.findall(r"```gherkin\n(.*?)```", text, re.S):
        m = re.search(r"Feature:\s*(RF\d\d)\s*-\s*(.+)", block)
        scen = []
        for sm in re.finditer(r"(  Scenario:\s*(RF\d\d\.\d+)\s*-\s*(.+?)\n(.*?))(?=\n  Scenario:|\Z)", block, re.S):
            scen.append({"id": sm.group(2), "title": sm.group(3).strip(), "text": sm.group(1).rstrip(),
                         "steps": len(STEP_RE.findall(sm.group(4)))})
        feats.append({"id": m.group(1), "title": m.group(2).strip(), "gherkin": block.strip(), "scenarios": scen})
    return intro, feats


def section(text, title, all_titles):
    heads = [(m.start(), m.end(), m.group(0)) for m in re.finditer(r"^#{1,6}\s*.*$", text, re.M)]
    for i, (s, e, h) in enumerate(heads):
        if title.lower() in h.lower():
            end = len(text)
            for s2, e2, h2 in heads[i + 1:]:
                if any(t.lower() in h2.lower() for t in all_titles if t != title):
                    end = s2
                    break
            return text[e:end]
    return None


def _load(p, default=None):
    try:
        return json.load(open(p, encoding="utf-8"))
    except Exception:
        return default


def evidence_texts(work, feat):
    d = os.path.join(work, "evidence")
    if not os.path.isdir(d):
        return {}
    return {fn[:-3]: open(os.path.join(d, fn), encoding="utf-8").read() for fn in sorted(os.listdir(d)) if fn.startswith(feat + ".")}


# --------------------------------------------------------------------------------------------------------------------
# Builders: one function per prompt
# --------------------------------------------------------------------------------------------------------------------
def build_glossary(work):
    data = _load(os.path.join(work, "features.json"))
    return fill(GLOSSARY, REQUIREMENTS_INTRO=data["intro"],
                REQUIREMENTS_GHERKIN="\n\n".join(f["gherkin"] for f in data["features"]))


def build_concept_profiles(work):
    """One prompt per feature, in the order of the requirements (no catalog: profiles come from the requirements only)."""
    data = _load(os.path.join(work, "features.json"))
    gl = open(os.path.join(work, "glossary.md"), encoding="utf-8").read()
    return [(f["id"], fill(CONCEPT_PROFILES, FEATURE_ID=f["id"], GLOSSARY=gl, REQUIREMENTS_INTRO=data["intro"],
                           FEATURE_GHERKIN=f["gherkin"])) for f in data["features"]]


def build_concept_matching(work, map_dir):
    """One prompt per feature, with the profiles saved in work/profiles/RFxx.json and the whole catalog."""
    data = _load(os.path.join(work, "features.json"))
    catalog = open(os.path.join(map_dir, "models_catalog.txt"), encoding="utf-8").read()
    out = []
    for f in data["features"]:
        prof = _load(os.path.join(work, "profiles", f"{f['id']}.json"), {"entities": []})
        ents = json.dumps({"entities": prof.get("entities", [])}, indent=1, ensure_ascii=False)
        out.append((f["id"], fill(CONCEPT_MATCHING, FEATURE_ID=f["id"], ENTITY_PROFILES=ents, MODEL_CATALOG=catalog)))
    return out


def build_explorers(work, cap=20):
    """One prompt per scenario, in the order of the requirements."""
    data = _load(os.path.join(work, "features.json")); out = []
    for f in data["features"]:
        ctx = open(os.path.join(work, "context", f"{f['id']}.md"), encoding="utf-8").read()
        for s in f["scenarios"]:
            out.append((s["id"], fill(EXPLORER, SCENARIO_ID=s["id"], FEATURE_ID=f["id"], EXPLORATION_CAP=str(cap),
                                      SCENARIO_STEPS=str(s["steps"]), FEATURE_TITLE=f["title"], FEATURE_GHERKIN=f["gherkin"],
                                      SCENARIO_TEXT=s["text"], FEATURE_CONTEXT=ctx)))
    return out


def build_shared(work):
    inv = _load(os.path.join(work, "inventory.json")); data = _load(os.path.join(work, "features.json"))
    ev_all = {}
    for f in data["features"]:
        ev_all.update(evidence_texts(work, f["id"]))
    excerpts = []
    for cid in inv["shared"]:
        for sid, t in ev_all.items():
            cs = section(t, "Components", EVIDENCE_PARTS) or ""
            i = cs.find(cid)
            if i >= 0:
                j = cs.find("\n- ", i + 1); k = cs.find("\n* ", i + 1)
                end = min([x for x in (j, k) if x > 0] or [len(cs)])
                excerpts.append(f"### {cid} (from {sid})\n{cs[i:end].strip()[:3000]}")
                break
    lst = "\n".join(f"- {c} — {inv['roles'].get(c, '')}" for c in inv["shared"]) or "(none)"
    return fill(SHARED, GUIDE_FORMAT=GUIDE_FORMAT, SYNTH_RULES=SYNTH_RULES,
                GLOSSARY=open(os.path.join(work, "glossary.md"), encoding="utf-8").read(),
                SHARED_COMPONENTS=lst, EVIDENCE_EXCERPTS="\n".join(excerpts) or "(none)")


def alternatives(work, map_dir, feature_id, inv_components):
    """Lower-ranked candidates of entities that share one best model, not confirmed by evidence (max. 3)."""
    mp = _load(os.path.join(work, "concepts", f"{feature_id}.json"), {"entities": []}); best = {}
    for e in mp.get("entities", []):
        cs = [c for c in e.get("candidates", []) if "#" in str(c.get("model_id", ""))]
        if cs:
            best[e["entity"]] = (max(cs, key=lambda c: CONF_RANK.get(c.get("confidence"), 0))["model_id"], cs)
    count = {}
    for m, _ in best.values():
        count[m] = count.get(m, 0) + 1
    bests = {m for m, _ in best.values()}; confirmed = {c.split("#")[1].split(".")[0] for c in inv_components}
    alts, conf = {}, {}
    for ent, (m, cs) in best.items():
        if count[m] < 2:
            continue
        for c in cs:
            mid = c["model_id"]; nm = mid.split("#")[-1]
            if mid != m and mid not in bests and nm not in confirmed:
                alts.setdefault(mid, set()).add(ent)
                conf[mid] = max(conf.get(mid, 0), CONF_RANK.get(c.get("confidence"), 0))
    cat = {ln.split(" ")[0]: ln for ln in open(os.path.join(map_dir, "models_catalog.txt"), encoding="utf-8").read().splitlines() if ln.strip()}
    M = _load(os.path.join(map_dir, "models.json"), {}); byname = {v["name"]: k for k, v in M.items()}

    def targets(k):
        return {byname.get(f["target"].split(".")[-1].strip("\"'")) for f in M.get(k, {}).get("fields", [])
                if f.get("type") in ("ForeignKey", "OneToOneField", "ManyToManyField") and f.get("target")} - {None}
    out = []
    for mid, es in sorted(alts.items(), key=lambda kv: (-conf[kv[0]], -len(kv[1]), kv[0]))[:3]:
        shared = {best[e][0] for e in es}
        links = [L for L in M if L != mid and mid in targets(L) and targets(L) & shared]
        line = cat.get(mid.split("#")[-1], "")
        if links:
            line += " | link models: " + " ; ".join(cat.get(M[L]["name"], M[L]["name"]) for L in links[:3])
        out.append((mid, sorted(es), line))
    return out


def build_syntheses(work, map_dir, guide_dir):
    """One prompt per feature, in the order of the requirements."""
    data = _load(os.path.join(work, "features.json")); inv = _load(os.path.join(work, "inventory.json"))
    cov = _load(os.path.join(work, "coverage.json"))
    sp = os.path.join(guide_dir, "SHARED.md")
    shared = open(sp, encoding="utf-8").read() if os.path.exists(sp) else "(no SHARED guide)"
    gl = open(os.path.join(work, "glossary.md"), encoding="utf-8").read(); out = []
    for f in data["features"]:
        fid = f["id"]; ctx = open(os.path.join(work, "context", f"{fid}.md"), encoding="utf-8").read()
        routes = ctx[ctx.find("## (d)"):] if "## (d)" in ctx else ""
        fi = inv["features"][fid]
        invl = "\n".join(f"- {c}" + (" [supports a covered step]" if c in fi["covered"] else "")
                         + (" [carries a rule]" if c in fi.get("rule", []) else "")
                         + (" [shared: described in SHARED]" if c in inv["shared"] else "") for c in fi["components"])
        alts = alternatives(work, map_dir, fid, fi["components"])
        alt_txt = fill(ALTERNATIVES, ALTERNATIVE_LINES="\n".join(f"  - {nm} (candidate for {', '.join(es)}): {ln}" for nm, es, ln in alts)) if alts else ""
        if fid in cov.get("no_coverage", []):
            mode = COVERAGE_NONE
        else:
            labels = "\n".join(f"- {sid}: {lab}" + (" [lowered by the inventory check]" if sid in cov.get("downgraded", {}) else "")
                               for sid, lab in cov["scenarios"].items() if sid.split(".")[0] == fid)
            mode = fill(COVERAGE_LABELS, LABELS=labels)
        evs = evidence_texts(work, fid)
        out.append((fid, fill(SYNTHESIS, FEATURE_ID=fid, COVERAGE_INSTRUCTIONS=mode, ALTERNATIVES=alt_txt,
                              GUIDE_FORMAT=GUIDE_FORMAT, SYNTH_RULES=SYNTH_RULES, GLOSSARY=gl, FEATURE_TITLE=f["title"],
                              FEATURE_GHERKIN=f["gherkin"], INVENTORY=invl, SHARED_GUIDE=shared,
                              EVIDENCE="\n".join(f"## Evidence {k}\n{v}" for k, v in evs.items()),
                              ROUTES_AND_DEPENDENCIES=routes)))
    return out
