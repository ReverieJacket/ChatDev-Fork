"""Prompts of the retrieval workflow (yaml_instance/retrieval_mapping.yaml).

Each prompt is a fixed template with <<NAME>> markers. The functions below fill the markers with data read from
WareHouse/<session>/retrieval/ (work/ and map/). Nothing else is added to the text.
"""
import json
import os
import ast
import re

# --------------------------------------------------------------------------------------------------------------------
# Templates
# --------------------------------------------------------------------------------------------------------------------
GLOSSARY = """You define, once for the whole execution, the English code identifier of every domain concept of the requirements below. Developer agents will build ONE system from many guides; every guide must use these same names.

Rules:
- One entry per domain concept (entities, roles, statuses, relations, important value sets). Use the requirement's own words to choose names; create a name only where the requirements give none.
- Identifier: CamelCase for entities, and the exact values the requirements give for value sets.
- Kind of each concept, one of: entity (something the system stores as its own record), role, state (a status or state value), value (a member of a value set), relation, query (a view or calculation the requirements ask for).
- Format of each entry, one per line:
  - <requirement term> → `<Identifier>` [<kind>]: <definition from the requirements>
- No other content.

Save the glossary with the tool save_glossary {"content": "<the glossary>"} — it checks the format and may refuse with the reasons; fix and call again. Then reply only "glossary saved".

# Requirements
<<REQUIREMENTS_INTRO>>

<<REQUIREMENTS_GHERKIN>>
"""

CONCEPT_PROFILES = """You describe the domain entities that feature <<FEATURE_ID>> needs, as the requirements define them. A later step compares these profiles with the data models of a reference repository, so describe structure: attributes, relations and operations.

List every domain entity this feature needs, using the glossary identifiers as entity names. For each, write its expected profile: attributes, relations (to which entities, one or many) and the operations the scenarios perform on it. Profile each entity on its own, even when the requirements or the glossary describe several entities with one umbrella term: its own attributes, what it contains or belongs to, and the operations on it.
In "contains", list the entities that, according to the requirements, this entity contains (its parts or children); leave it empty if the requirements say it contains none.

Save the profiles with the tool save_profiles, with these arguments ("feature" is the code of this request, <<INSTANCE_CODE>>; copy it exactly):
{"feature": "<<INSTANCE_CODE>>", "entities": [{"entity": "<glossary identifier>", "profile": "...", "contains": ["<glossary identifier>", ...]}]}
The tool checks them and may refuse with the reasons; fix and call again. Then reply only "profiles saved for <<FEATURE_ID>>".

# Glossary
<<GLOSSARY>>

# Requirement context
<<REQUIREMENTS_INTRO>>

# Feature
<<FEATURE_GHERKIN>>
"""

CONCEPT_MATCHING = """You map the domain entities of the requirements to the data models of a reference repository (Django). You do NOT match by name: the reference may use different words for the same concept, and may split or merge concepts differently from the requirements. You match by structure.

The entity profiles below come from the requirements: for each entity, its profile in each feature that uses it, and the entities it contains. For each entity, find the model(s) in the catalog whose fields and relations best fit the profiles, including link models (a model with two foreign keys connecting two others). Give the evidence (which fields/relations match) and the mismatch (which do not). Confidence: high / medium / low. If nothing fits, use model_id "no match" with confidence "no match" and say why in the mismatch. When one model is the best fit for several entities, check for each of them whether a different model fits its own profile (its relations and the operations on it) and list that model as a candidate too, with its evidence. An entity and an entity it contains are different concepts.

Save the result with the tool save_concepts, with one item per entity below:
{"entities": [{"entity": "<entity name, as below>", "candidates": [{"model_id": "path#Class", "confidence": "high|medium|low|no match", "evidence": "...", "mismatch": "..."}]}]}
The tool checks them and may refuse with the reasons; fix and call again. Then reply only "concepts saved".

# Entity profiles (from the requirements)
<<ENTITY_PROFILES>>

# Model catalog of the reference (one line per model: Name [file] (bases) [abstract] [proxy] [unused]: field:type->target, ...; the flags appear only when they apply; [unused] = no view, serializer or query outside the model file uses it)
<<MODEL_CATALOG>>
"""

EXPLORER = """# SYSTEM
You explore a reference repository (Django/DRF backend) to collect evidence for ONE scenario of a feature. You do not write or run code.

## Tools (call them as function tools; every exploration tool needs the argument "scenario": "<<SCENARIO_ID>>")
Exploration tools (at most <<EXPLORATION_CAP>> calls for this scenario; the tools enforce the limit; each output starts with its call number, "[call N]"):
- list_models {"scenario": "...", "text": optional filter} — model catalog; the filter matches any part of a line (model name, field name, field type or relation target).
- list_repository_structure {"scenario": "...", "path": optional prefix}
- search_keyword_include_code {"scenario": "...", "keyword_or_code": "...", "query_intent": "..."} — literal, case-insensitive search.
- view_file_content {"scenario": "...", "file_path": "relative/path"}
- view_class_details {"scenario": "...", "class_id": "path/file.py#Class"} — source with decorators + what it uses / who uses it.
- view_function_details {"scenario": "...", "function_id": "path/file.py#func" or "path/file.py#Class.method"}
- view_symbols {"scenario": "...", "ids": ["path/file.py#Class", "path/file.py#Class.method", "path/file.py", ...]} — reads up to 10 classes, functions or files in one call; each id counts as one call.
- find_references / find_dependencies {"scenario": "...", "symbol_id": "..."} — callers / callees, framework links, references by name.
- list_routes {"scenario": "...", "pattern": "text"} — handlers whose route path or id contains the text, one line per handler; use a specific path segment or handler name.
- orm_usage {"scenario": "...", "symbol_prefix": "path/file.py#Class", "table": "text"}
Evidence tools (not counted):
- read_evidence {"scenario": "<<SCENARIO_ID>>"} — summary of the evidence already saved for other scenarios of <<FEATURE_ID>>; add "other_scenario": "RFxx.n" to read one in full.
- save_evidence — saves your evidence, in the format below. It checks it and may refuse with the reasons; fix and call again.

## Rules
- Use ONLY these tools to look at the repository. <<START>> from the feature context below (computed from the repository graph). Prefer following the graph (view_* show who uses / what is used; find_references / find_dependencies) over keyword search. Do not repeat what earlier evidence already established.
- When you already know several components or files to read (the ones a tool output just showed, or several of the feature context), read them together with one view_symbols call instead of one call each.
- Concepts by structure, not by word: before marking a step not covered, check the concept mapping and structural traces (list_models with a field/relation, orm_usage on the mapped tables, the classes that use the mapped models).
- Before concluding that the reference lacks a behavior, look for flows that reach the same effect under other names or in another part of the system, and look where rules usually live: decorators, permission classes, base classes, serializer validation and other view layers that serve the same operations.
- Evidence rule: state only behavior a tool output showed you. Do not infer a rule from a name.
- Read what you cite: every component on a covered or partial step, and every permission class or decorator named in its note, must have been opened with view_class_details, view_function_details or view_file_content in this run.
- A "Given" step is covered only if the evidence shows the component that creates that state.
- The reference may have more than one view layer for the same operations; record which layer applies the scenario's rules.
- Errors: before stating what response an unhandled exception produces, check how the base view class handles exceptions, and say whether the exception is Django's or DRF's; if no tool output showed it, say only that the exception is not handled locally.
- Stop when every Gherkin step of the scenario is resolved, or when the tools report the limit.

## Evidence (save_evidence arguments)
- "scenario": "<<SCENARIO_ID>>"
- "traceability": one object per Gherkin step of the scenario (<<SCENARIO_STEPS>> steps, numbered from 1 in order): {"step": <number>, "status": ..., "components": ["path/file.py#Name", ...], "calls": [<call numbers>], "note": "<what the code shows for this step>"}. Status:
  - "covered": the reference does what the step says; list the component(s) that do it.
  - "partial": the mechanism exists but is built differently or does only part of the step; list the component(s) and say in the note what differs.
  - "not covered": the reference does not do it; in "calls", list the calls that looked for it, including at least one that opened code where the behavior would be (searches alone do not show absence).
  - "not verified": you could not check it.
  You do not need to give the calls of covered and partial steps: the tool finds the calls that opened their components.
- "components": markdown; for each confirmed component: id (path/file.py#Name) — one-line role — and its signature as seen (class header with bases, field declarations, method headers with decorators, bodies replaced by "...").
- "flow": markdown; how the components communicate in this scenario (route → permission → view → serializer → model/save → tasks/signals).
- "differences": markdown, one bullet per item, each starting with its kind:
  - "[requirement only]": what the scenario needs that the reference does not do (or does differently);
  - "[reference only]": a rule or restriction the reference applies that the scenario does not ask for (someone following the pattern would reproduce it);
  - "[pitfall]": a trap seen in the code that matters to the scenario (including how errors are handled, only if a tool output showed it).
  The tool refuses a bullet without one of these three kinds.
- "not_verified": one line.

When save_evidence answers "evidence saved", reply only "evidence saved for <<SCENARIO_ID>>".

# USER
## Feature <<FEATURE_ID>> - <<FEATURE_TITLE>>
<<FEATURE_GHERKIN>>

## YOUR SCENARIO
<<SCENARIO_TEXT>>

## Feature context (computed from the repository map)
<<FEATURE_CONTEXT>>
"""

NAMING_RULES = """## The guide never shows the reference
The developer agent never sees the reference repository and must not depend on it.
- Never write in the guide a name, file path, route or field name of the reference, nor the words the reference uses for its own concepts: not the ids of the inventory, not the names in the evidence or the model catalog. The tool refuses a guide with them. The reference names that must not appear are listed at the end of this message.
- Name each unit by its role in Django/DRF combined with the glossary identifier. Keep the framework names: base classes, decorators, DRF method names, ORM features (APIView, ModelViewSet, BasePermission, serializers.ValidationError, annotate, Subquery, Case/When, select_for_update, transactions).
- Fields and values come from the requirements and the glossary, not from the reference.
- Routes are named after the glossary resources and use only the scopes the requirements define (no tenant or account segment the requirements do not have); mark each route "route name proposed".
- Never ask to consult, choose or confirm anything in the reference. Never write "mirror", "copy", "same as" or "as in the reference": describe what the unit does.
- Reference names appear only in the trace argument of save_guide."""

SYNTH_RULES = """## Noise rules
1. One family of views per role: when the reference has two view layers for the same operations, describe the layer whose components carry the rules of the covered steps (marked [carries a rule] in the inventory); only on a tie, the one used in more Traceability lines. A component marked [supports a covered step] is described in section 4 or 5, never only in section 7. Mention the other layer in section 7 only when it behaves differently.
2. Fields and decorators only when they matter to the feature: fields cited in the Gherkin, in a validation or in the flow; decorators that carry behavior (permission, transaction, task). Leave out cache, documentation and webhook decorators, read replicas, external ids, feature flags and cache invalidation, unless a scenario asks for them.
3. Each difference appears once: section 1 gives the label and half a sentence; the detail goes only in section 7; steps refer to it.
4. No "not verified" lists in the guide.
5. A component is out of scope only if it is on no call path of the feature's scenarios (route, permission, view, serializer, model, task, signal); then drop it in the trace with the reason "not required by the requirement". Components on a call path stay.
6. Only pitfalls that someone following the pattern would reproduce.
7. Libraries: Django and Django REST Framework with the features the flows use (ORM queries, transactions, serializers, permissions, views), plus every other library whose use the evidence shows.
8. Error handling only if the evidence shows it. Do not state the response an exception produces unless the evidence shows how the base view handles it; when you cite an exception, say whether it is Django's or DRF's.
9. The structural pattern always has a routes unit, with the routes the feature needs (see the naming rules).
10. Section 7 covers both directions: what the feature requires that the reference does not do, and rules or restrictions the reference applies that the feature does not ask for (a developer following a common pattern would reproduce them). The evidence marks each difference with its kind: a [reference only] item is never a rule the feature must apply; it appears only as a "do not reproduce" pitfall, or not at all. A rule of a pitfall is always a rule written in a scenario of the feature.
11. Absence claims: state that a rule or behavior is missing only when the evidence supports it (a not covered Traceability line, a difference recorded in the evidence). If evidence of different scenarios disagrees, the one that cites the component's code wins.
12. Each statement of behavior belongs to the component cited on the same evidence line.
13. Field types and defaults: when evidence disagrees with the model catalog line, the catalog line wins.
14. When the reference builds a scenario's result in the client (several calls), a step adds the endpoint that returns that result.
15. From the evidence take only the structure: units, signatures, call flow, libraries. Every rule of sections 4 and 5 (who may do what, what is refused, how a value is validated, what is visible, what changes) is a rule a scenario states, with the scenario id after it. A behavior of the evidence that no scenario states is not built: it goes to section 7 as "do not reproduce", or is left out.
16. Relations and their cardinality come from the text of the requirements; when the text does not decide, use the simplest one and state the choice.
## Never include function bodies, whole files or code examples."""

STEP_RULES = """## Implementation steps (section 6)
- Numbered steps that reach section 1; each step names the units it touches and describes the result to reach.
- A step applies every difference of section 7 that affects it, and never keeps a behavior that section 7 says differs from the requirement. In section 1, a covered scenario with a difference in section 7 does not use "exactly".
- A step is never conditional when the scenario decides. It is conditional only when the requirements say nothing, and then it already makes the default choice.
- Do not create the model of a glossary entity: extend the one in the Domain model of SHARED, by name. Do not redefine the rules SHARED defines (derived states and values, validations, roles); refer to SHARED.
- When a step depends on a rule of another feature (see the feature list), refer to it ("see RFxx step N") instead of redefining it.

## Pitfalls (section 7)
- Each pitfall in three parts: the rule of the requirement, citing the scenario; the tempting wrong implementation (what a common pattern would do); how to check it, as a one-line acceptance test. End it with the step that handles it: "(step N)".
- Section 1 ends with one line: "Pitfalls that change the result: <titles of the critical pitfalls>"."""

GUIDE_FORMAT = """## Guide format (English markdown, exactly these 7 headings, in this order)
## 1. Feature objective and coverage
## 2. Libraries and their roles
## 3. Structural pattern
## 4. Core components
## 5. Call flow
## 6. Implementation steps
## 7. Differences and pitfalls
Section 3: the units the feature needs and the role of each. Section 4: components nested under the units of section 3, each with a one-line role and its signature without body as a Python code block (class header with bases; field declarations; method headers with decorators followed by "..."). Section 5: one flow per scenario."""

TRACE_RULES = """## Trace (save_guide argument "trace", kept outside the guide)
One object per component of the inventory, with its id exactly as in the inventory:
- {"reference": "<id>", "shared_unit": "<exact name of a SHARED unit>"} when a SHARED unit covers it (the SHARED units are listed in the heading of the SHARED guide below), or
- {"reference": "<id>", "unit": "<exact title of a unit or component of section 4 of this guide>"}, or
- {"reference": "<id>", "dropped": "<concrete reason>"}.
Use the names exactly as written, without adding words. A component marked [supports a covered step] needs a unit described in section 4 or 5, or, when it is marked [shared], its SHARED unit. A component marked [shared] uses its SHARED unit, without repeating its signature."""

SHARED = """You write ONE guide, SHARED, that developer agents read first. It has two parts, in section 4:
1. The "Domain model" unit, first: the model of every entity of the glossary, written from the requirements (not from the reference): fields with types, date names, relations (including the hierarchy and the constraints the requirements give), value sets, and the cross-cutting rules the requirements state (counting rules, account states, validations shared by several features, the access of each role), and that states that depend on the passing of time are computed when read. Every value a scenario reads is stored in the Domain model or computable from what it stores; what must be stored for that is declared in it. Every feature guide extends these models by name.
2. The shared units: the components that more than one feature uses, at the same depth as a feature guide, so that the feature guides can refer to them instead of repeating.
Use only the material below, and state only what it supports. Section 1: what these units are for and which features use them (no coverage lines). Section 6: the order in which to build the domain model and the shared units. Section 7: the cross-cutting pitfalls (exception handling, deletion and cascades, role checks, counting rules), in the three-part form. Describe the behavior of base classes only if the evidence shows it.

<<NAMING_RULES>>

<<GUIDE_FORMAT>>

<<SYNTH_RULES>>

<<TRACE_RULES>>

Save with the tool save_guide {"item": "SHARED", "content": "<the guide>", "trace": [...]} — it checks it and may refuse with the reasons; fix and call again. Then reply only "guide saved for SHARED".

# Glossary (the part after "in the reference" is the model of the reference, for reading the evidence only)
<<GLOSSARY>>

# Requirements
<<REQUIREMENTS>>

# Shared components (inventory of two or more features; reference ids, for the trace only)
<<SHARED_COMPONENTS>>

# Evidence excerpts about them
<<EVIDENCE_EXCERPTS>>

# Behavior seen only in the reference (marked [reference only] in the evidence): no scenario asks for it. Do not build it; it may appear only in section 7 as "do not reproduce"
<<REFERENCE_ONLY>>

# Model catalog lines of the models involved (for field types and defaults only; relations and their cardinality come from the requirements)
<<CATALOG_LINES>>

# Reference names that must not appear in the guide
<<REFERENCE_NAMES>>
"""

SYNTHESIS = """You write the implementation guide of feature <<FEATURE_ID>> for a developer agent that will implement this feature in a NEW Django + DRF backend (HTTP API, no UI). The developer never sees the reference repository: the guide is a structural pattern learned from it, written in the terms of the requirements. Use only the material below, and state only what it supports.

Rules for this synthesis:
- Sections 3, 4 and 5 describe the pattern that solves the feature, learned from how the reference solves it, with one flow per scenario the reference covers. Do not invent units the evidence does not support; what the feature needs beyond the reference goes as steps in section 6 and as differences in section 7.
- Inventory: every component of the inventory is in the trace, covered by a unit of the guide or dropped with a concrete reason.
- <<COVERAGE_INSTRUCTIONS>>

<<NAMING_RULES>>

<<GUIDE_FORMAT>>

<<STEP_RULES>>

<<SYNTH_RULES>>

<<TRACE_RULES>>

Save with the tool save_guide {"item": "<<FEATURE_ID>>", "content": "<the guide>", "trace": [...]} — it checks it and may refuse with the reasons; fix and call again. Then reply only "guide saved for <<FEATURE_ID>>".

# Glossary (the part after "in the reference" is the model of the reference, for reading the evidence only)
<<GLOSSARY>>

# Features of the requirements (for references between guides)
<<FEATURE_LIST>>

# Feature <<FEATURE_ID>> - <<FEATURE_TITLE>>
<<FEATURE_GHERKIN>>

# Inventory of confirmed components (reference ids, for the trace only)
<<INVENTORY>>

# SHARED guide (already written; its units: <<SHARED_UNITS>>)
<<SHARED_GUIDE>>

# Evidence per scenario
<<EVIDENCE>>

# Behavior seen only in the reference (marked [reference only] in the evidence): no scenario asks for it. Do not build it; it may appear only in section 7 as "do not reproduce"
<<REFERENCE_ONLY>>

# Model catalog lines of the models involved (for field types and defaults only; relations and their cardinality come from the requirements)
<<CATALOG_LINES>>

# From the feature context: routes of the reference and declared dependencies (to see which handlers serve the feature; never write these routes in the guide)
<<ROUTES_AND_DEPENDENCIES>>

# Reference names that must not appear in the guide
<<REFERENCE_NAMES>>
"""

# Sub-templates used to build <<COVERAGE_INSTRUCTIONS>> of SYNTHESIS
COVERAGE_LABELS = """Coverage labels (computed from the evidence; copy them exactly, one line per scenario in section 1, adding only a half-sentence reason for partial / not covered, without reference names):
<<LABELS>>
Format of each line: "- <scenario id> <scenario name>: <label> — <reason>".
For a scenario marked [lowered by the inventory check] (the marker is for you; do not copy it into the guide): its central concept may have been mapped to a reference model that also stands for another concept of the feature. Write your own half-sentence reason, and do not describe that concept as present in the reference unless the evidence shows a model of its own."""

COVERAGE_NONE = "This feature is confirmed as having NO REFERENCE COVERAGE. Write the short guide: section 1 states 'no reference coverage' and which concepts had no counterpart; sections 3 to 5 only point to the SHARED units the feature uses, with no invented pattern; section 6 gives the steps from the requirement; section 7 the warnings."

COHERENCE = """You check that the implementation steps of the feature guides are coherent with each other and with the Domain model of SHARED, because ONE developer agent will build ONE system from all of them.

Find conflicts of these kinds:
- the same entity created again, or shaped differently (fields, types, date names, relations) from the Domain model or between guides;
- the same rule decided differently in two guides (derived states and values, permissions and roles, validations, deletion, counting rules);
- a step that contradicts the requirements or the Domain model;
- a step that depends on a rule of another feature without referring to it.
Use the list of declared classes below (facts found by script) to see the same entity or the same unit declared in more than one guide or outside the Domain model.
Precedence: the requirements win over SHARED, and SHARED wins over the feature guides. When SHARED contradicts the requirements, the conflict lists "SHARED" and the feature guides that repeat the part in conflict.
For each conflict give the guides that must change, the entity or rule, the conflict, and the resolution: the version to keep, following the requirements, then SHARED. Do not report differences of style or wording.

Save with the tool save_conflicts {"conflicts": [{"features": ["SHARED" or "RFxx", ...], "entity": "...", "conflict": "...", "resolution": "..."}]} (an empty list if there is none). Then reply only "conflicts saved".

# Requirements
<<REQUIREMENTS>>

# SHARED, section 4 (Domain model and shared units)
<<SHARED_SECTION_4>>

# Implementation steps of each guide
<<STEPS>>

# Classes declared in the code of section 4 of each guide, by base class (found by script)
<<DECLARED_CLASSES>>
"""

SHARED_CHECK = """You check the SHARED guide against the requirements before the feature guides are written from it: every feature guide extends its Domain model and refers to its units, so an error here reaches all of them.

Find in SHARED:
- statements that contradict the scenarios of the requirements or leave out part of what they state;
- rules (who may do what, what is refused, how a value is validated, what is visible) that no scenario states: remove them, or move them to section 7 as "do not reproduce";
- values a scenario reads that the Domain model neither stores nor can compute from what it stores;
- relations whose cardinality differs from the text of the requirements.
Compare with the text of the scenarios, not with the glossary (the glossary is a summary). Do not report differences of style or wording, nor what the requirements do not decide.

If you find nothing, do not call any tool and reply only "SHARED unchanged".
Otherwise revise SHARED: change only the statements you found, keep every other part, every unit name and every heading as it is, and save the whole guide with the tool save_guide {"item": "SHARED", "content": "<the whole revised guide>"} — leave out "trace": the saved one is kept. It checks it and may refuse with the reasons; fix and call again. Then reply only "SHARED revised".

<<NAMING_RULES>>

<<GUIDE_FORMAT>>

# Requirements
<<REQUIREMENTS>>

# Glossary
<<GLOSSARY>>

# SHARED guide as saved
<<SHARED_GUIDE>>

# Reference names that must not appear in the guide
<<REFERENCE_NAMES>>
"""

NO_SHARED = "There is no SHARED guide to check. Do not call any tool. Reply only \"SHARED unchanged\"."

REVIEW = """You review the implementation guide of feature <<FEATURE_ID>> before a developer agent builds from it. Precedence: the requirements, then SHARED, then this guide.
1. Apply the resolution of each conflict below, found between the guides of the system (none: skip this part).
2. Find the statements of this guide that contradict the scenarios of feature <<FEATURE_ID>> or leave out part of what they state, and the rules (who may do what, what is refused, how a value is validated, what is visible) that no scenario states. Compare with the text of the scenarios.
If there is nothing to change, do not call any tool and reply only "guide unchanged".
Otherwise revise the guide: change only what the conflicts and the findings require, keep every other part, the coverage lines of section 1, every unit name and every heading as they are, and save the whole guide with the tool save_guide {"item": "<<FEATURE_ID>>", "content": "<the whole revised guide>"} — leave out "trace": the saved one is kept. It checks it and may refuse with the reasons; fix and call again. Then reply only "guide revised for <<FEATURE_ID>>".

<<NAMING_RULES>>

<<GUIDE_FORMAT>>

<<STEP_RULES>>

# Conflicts to resolve in this guide
<<CONFLICTS>>

# The guide of <<FEATURE_ID>> as saved
<<GUIDE>>

# Feature <<FEATURE_ID>> - <<FEATURE_TITLE>>
<<FEATURE_GHERKIN>>

# Features of the requirements (for references between guides)
<<FEATURE_LIST>>

# SHARED guide
<<SHARED_GUIDE>>

# Reference names that must not appear in the guide
<<REFERENCE_NAMES>>
"""

SHARED_REVIEW = """You revise the SHARED guide to resolve the conflicts below, found between the guides of the system after they were written. Precedence: the requirements win over SHARED. Apply each resolution; change only what the conflicts require and keep every other part, every unit name and every heading as they are. Save the whole guide with the tool save_guide {"item": "SHARED", "content": "<the whole revised guide>"} — leave out "trace": the saved one is kept. It checks it and may refuse with the reasons; fix and call again. Then reply only "guide revised for SHARED".

<<NAMING_RULES>>

<<GUIDE_FORMAT>>

# Conflicts to resolve in SHARED
<<CONFLICTS>>

# SHARED guide as saved
<<SHARED_GUIDE>>

# Requirements
<<REQUIREMENTS>>

# Reference names that must not appear in the guide
<<REFERENCE_NAMES>>
"""

NO_RETRY = "Every scenario already has its evidence. Do not call any tool. Reply only \"no retry\"."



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


DESCRIPTION_ITEM = """{sid} - Rules of the feature description
  This item is not a Gherkin scenario: it lists the rules stated in the description of feature {fid}, which the
  scenarios do not necessarily cover. Each numbered rule is one step of the traceability (step N is rule N). Look in
  the reference for the code that applies each rule.
{rules}"""


def feature_description(block):
    """The text between the "Feature:" line and the first scenario."""
    lines = block.splitlines()
    start = next((i for i, ln in enumerate(lines) if re.match(r"\s*Feature:", ln)), None)
    if start is None:
        return ""
    out = []
    for ln in lines[start + 1:]:
        if re.match(r"\s*Scenario:", ln):
            break
        out.append(ln)
    return "\n".join(out).strip()


def description_rules(desc):
    """The rules of a feature description, one per sentence or list item. Wrapped lines are joined; a list item
    starts at "-", "*" or "N."; a line ending with ";" ends an item; a sentence ending with ":" introduces the next
    item and is joined to it."""
    items, cur = [], ""
    for ln in desc.splitlines():
        s = ln.strip()
        if not s:
            continue
        if re.match(r"^([-*]|\d+\.)\s+", s):
            if cur:
                items.append(cur)
            cur = re.sub(r"^([-*]|\d+\.)\s+", "", s)
        else:
            cur = (cur + " " + s).strip()
        if cur.endswith(";"):
            items.append(cur); cur = ""
    if cur:
        items.append(cur)
    out, lead = [], ""
    for it in items:
        for sent in re.split(r"(?<=[.])\s+(?=[A-Z(\"])", it):
            sent = sent.strip()
            if not sent:
                continue
            if sent.endswith(":") and not lead:
                lead = sent; continue
            out.append((lead + " " + sent).strip() if lead else sent); lead = ""
    if lead:
        out.append(lead)
    return out


def parse_requirements(text):
    """(intro, features): features = [{id, title, gherkin, scenarios: [{id, title, text, steps}]}]. When the
    description of a feature states rules, the first item of its scenarios is RFxx.0, the list of those rules (with
    "rules"), explored like a scenario but not counted in the coverage of section 1."""
    intro = text.split("```gherkin")[0].strip()
    feats = []
    for block in re.findall(r"```gherkin\n(.*?)```", text, re.S):
        m = re.search(r"Feature:\s*(RF\d\d)\s*-\s*(.+)", block)
        scen = []
        for sm in re.finditer(r"(  Scenario:\s*(RF\d\d\.\d+)\s*-\s*(.+?)\n(.*?))(?=\n  Scenario:|\Z)", block, re.S):
            scen.append({"id": sm.group(2), "title": sm.group(3).strip(), "text": sm.group(1).rstrip(),
                         "steps": len(STEP_RE.findall(sm.group(4)))})
        rules = description_rules(feature_description(block))
        if rules:
            sid = f"{m.group(1)}.0"
            scen.insert(0, {"id": sid, "title": "Rules of the feature description", "rules": rules, "steps": len(rules),
                            "text": DESCRIPTION_ITEM.format(sid=sid, fid=m.group(1),
                                                            rules="\n".join(f"  {i}. {r}" for i, r in enumerate(rules, 1)))})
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


REF_ONLY_RE = re.compile(r"^[-*]\s+[*_ \"'`\u201c\u201d\u2018\u2019]*\[reference only\]", re.I)


def _expand_list_lines(text):
    """A line holding a list written as Python or JSON (an evidence field saved from a list) becomes one bullet per item."""
    out = []
    for ln in text.splitlines():
        s = ln.strip()
        if s.startswith(("['", '["')) and s.endswith("]"):
            try:
                items = ast.literal_eval(s)
                if isinstance(items, list):
                    out += ["- " + re.sub(r"^\s*[-*]\s+", "", str(i).strip()) for i in items if str(i).strip()]
                    continue
            except Exception:
                pass
        out.append(ln)
    return "\n".join(out)


def split_reference_only(text):
    """(evidence without its [reference only] bullets, those bullets). The bullet ends at the next top-level bullet or
    heading; its indented lines go with it."""
    keep, moved, cur = [], [], None
    for ln in _expand_list_lines(text).splitlines():
        if re.match(r"^([-*]\s|#)", ln):
            cur = moved if REF_ONLY_RE.match(ln) else keep
        (cur if cur is not None else keep).append(ln)
    return "\n".join(keep), "\n".join(moved)


def reference_only_block(texts):
    """The [reference only] bullets of several evidences, with the scenario id: {sid: text} -> markdown."""
    out = []
    for sid, t in texts.items():
        _, moved = split_reference_only(section(t, "Differences and pitfalls", EVIDENCE_PARTS) or "")
        if moved.strip():
            out.append(f"## {sid}\n{moved.strip()}")
    return "\n".join(out) or "(none)"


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


def build_concept_profiles(work, codes):
    """One prompt per feature, in the order of the requirements (no catalog: profiles come from the requirements only).
    `codes`: the instance code of each feature."""
    data = _load(os.path.join(work, "features.json"))
    gl = open(os.path.join(work, "glossary.md"), encoding="utf-8").read()
    return [(f["id"], fill(CONCEPT_PROFILES, FEATURE_ID=f["id"], INSTANCE_CODE=codes[f["id"]], GLOSSARY=gl, REQUIREMENTS_INTRO=data["intro"],
                           FEATURE_GHERKIN=f["gherkin"])) for f in data["features"]]


def build_concept_matching(work, map_dir):
    """One prompt for the whole requirements: per entity, its profile in each feature and what it contains, plus the
    whole catalog."""
    data = _load(os.path.join(work, "features.json"))
    catalog = open(os.path.join(map_dir, "models_catalog.txt"), encoding="utf-8").read()
    ents = {}
    for f in data["features"]:
        prof = _load(os.path.join(work, "profiles", f"{f['id']}.json"), {"entities": []})
        for e in prof.get("entities", []):
            m = ents.setdefault(e["entity"], {"contains": [], "profiles": []})
            m["profiles"].append(f"- {f['id']}: {e.get('profile', '')}")
            m["contains"] += [y for y in (e.get("contains") or []) if y not in m["contains"]]
    blocks = [f"### {n}" + (f" (contains: {', '.join(m['contains'])})" if m["contains"] else "") + "\n" + "\n".join(m["profiles"])
              for n, m in ents.items()]
    return fill(CONCEPT_MATCHING, ENTITY_PROFILES="\n\n".join(blocks), MODEL_CATALOG=catalog)


def build_explorers(work, cap=20):
    """One prompt per scenario, in the order of the requirements."""
    data = _load(os.path.join(work, "features.json")); out = []
    for f in data["features"]:
        ctx = open(os.path.join(work, "context", f"{f['id']}.md"), encoding="utf-8").read()
        for i, s in enumerate(f["scenarios"]):
            start = ("Start with read_evidence, then" if i else
                     f"This is the first scenario of {f['id']}: no evidence is saved yet, so do not call read_evidence; start")
            out.append((s["id"], fill(EXPLORER, START=start, SCENARIO_ID=s["id"], FEATURE_ID=f["id"], EXPLORATION_CAP=str(cap),
                                      SCENARIO_STEPS=str(s["steps"]), FEATURE_TITLE=f["title"], FEATURE_GHERKIN=f["gherkin"],
                                      SCENARIO_TEXT=s["text"], FEATURE_CONTEXT=ctx)))
    return out


# Names of Django, DRF and Python that a guide may use even when the reference defines classes with the same name
FRAMEWORK_NAMES = {
    "Meta", "Model", "Manager", "QuerySet", "ModelSerializer", "Serializer", "ListSerializer", "HyperlinkedModelSerializer",
    "APIView", "GenericAPIView", "ViewSet", "ModelViewSet", "GenericViewSet", "ReadOnlyModelViewSet", "ListAPIView",
    "CreateAPIView", "RetrieveAPIView", "UpdateAPIView", "DestroyAPIView", "ListCreateAPIView", "RetrieveUpdateDestroyAPIView",
    "BasePermission", "IsAuthenticated", "AllowAny", "IsAdminUser", "IsAuthenticatedOrReadOnly", "Response", "Request",
    "ValidationError", "PermissionDenied", "NotFound", "Http404", "ObjectDoesNotExist", "DoesNotExist", "IntegrityError",
    "APIException", "AuthenticationFailed", "NotAuthenticated", "TextChoices", "IntegerChoices", "Choices", "Enum", "IntEnum",
    "AbstractBaseUser", "AbstractUser", "PermissionsMixin", "BaseUserManager", "UserManager", "AppConfig", "User", "Group",
    "Permission", "ContentType", "Q", "F", "Count", "Sum", "Avg", "Max", "Min", "Case", "When", "Value", "Subquery",
    "OuterRef", "Exists", "Prefetch", "Coalesce", "ExpressionWrapper", "Func", "PageNumberPagination", "LimitOffsetPagination",
    "CursorPagination", "DjangoFilterBackend", "SearchFilter", "OrderingFilter", "SessionAuthentication",
    "BasicAuthentication", "TokenAuthentication", "DefaultRouter", "SimpleRouter", "PasswordResetTokenGenerator",
    "Signal", "TestCase", "APITestCase", "APIClient", "UUIDField", "CharField", "TextField", "DateField", "DateTimeField",
    "BooleanField", "IntegerField", "ForeignKey", "OneToOneField", "ManyToManyField", "JSONField", "EmailField"}

GLOSS_ID_RE = re.compile(r"^\s*[-*]\s*.+?\s*→\s*`([^`]+)`", re.M)


def glossary_ids(work):
    p = os.path.join(work, "glossary.md")
    return GLOSS_ID_RE.findall(open(p, encoding="utf-8").read()) if os.path.exists(p) else []


def reference_names(work, map_dir):
    """Names of the reference that a guide must not show: the classes and functions of the inventory and the model
    names of the catalog, except glossary identifiers and framework names."""
    inv = _load(os.path.join(work, "inventory.json"), {"features": {}, "shared": []})
    names = set()
    for d in inv.get("features", {}).values():
        for cid in d.get("components", []):
            names.add(cid.split("#", 1)[1].split(".")[0])
    for cid in inv.get("shared", []):
        names.add(cid.split("#", 1)[1].split(".")[0])
    for v in (_load(os.path.join(map_dir, "models.json"), {}) or {}).values():
        names.add(v["name"])
    keep = {g.lower() for g in glossary_ids(work)} | {n.lower() for n in FRAMEWORK_NAMES}
    return sorted(n for n in names if n and n.lower() not in keep and len(n) > 2)


def catalog_lines(map_dir, model_ids):
    """Catalog lines of the given model ids (path#Name), in the order given."""
    cat = {}
    for ln in open(os.path.join(map_dir, "models_catalog.txt"), encoding="utf-8").read().splitlines():
        m = re.match(r"^(\S+) \[([^\]]+)\]", ln)
        if m:
            cat[f"{m.group(2)}#{m.group(1)}"] = ln
    out = [cat[i] for i in dict.fromkeys(model_ids) if i in cat]
    return "\n".join(out) or "(none)"


def feature_list(data):
    return "\n".join(f"- {f['id']} - {f['title']}" for f in data["features"])


def shared_units(work):
    tr = _load(os.path.join(work, "trace", "SHARED.json"), {"trace": []})
    return sorted(set(tr.get("units", [])) | {t["unit"] for t in tr.get("trace", []) if t.get("unit")})


def _models_of(work, map_dir, comp_ids, feature_ids):
    models = _load(os.path.join(map_dir, "models.json"), {}) or {}
    ids = [c for c in comp_ids if c in models]
    for fid in feature_ids:
        mp = _load(os.path.join(work, "concepts", f"{fid}.json"), {"entities": []})
        ids += [e.get("chosen") for e in mp.get("entities", []) if "#" in str(e.get("chosen", ""))]
    return ids


def build_shared(work, map_dir):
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
    req = open(os.path.join(work, "requirements.md"), encoding="utf-8").read()
    return fill(SHARED, NAMING_RULES=NAMING_RULES, GUIDE_FORMAT=GUIDE_FORMAT, SYNTH_RULES=SYNTH_RULES, TRACE_RULES=TRACE_RULES,
                GLOSSARY=open(os.path.join(work, "glossary.md"), encoding="utf-8").read(), REQUIREMENTS=req,
                SHARED_COMPONENTS=lst, EVIDENCE_EXCERPTS="\n".join(excerpts) or "(none)",
                REFERENCE_ONLY=reference_only_block(ev_all),
                CATALOG_LINES=catalog_lines(map_dir, _models_of(work, map_dir, inv["shared"], [f["id"] for f in data["features"]])),
                REFERENCE_NAMES=", ".join(reference_names(work, map_dir)) or "(none)")


def build_syntheses(work, map_dir, guide_dir):
    """One prompt per feature, in the order of the requirements."""
    data = _load(os.path.join(work, "features.json")); inv = _load(os.path.join(work, "inventory.json"))
    cov = _load(os.path.join(work, "coverage.json"))
    sp = os.path.join(guide_dir, "SHARED.md")
    shared = open(sp, encoding="utf-8").read() if os.path.exists(sp) else "(no SHARED guide)"
    units = ", ".join(shared_units(work)) or "(none)"
    gl = open(os.path.join(work, "glossary.md"), encoding="utf-8").read(); out = []
    banned = ", ".join(reference_names(work, map_dir)) or "(none)"
    for f in data["features"]:
        fid = f["id"]; ctx = open(os.path.join(work, "context", f"{fid}.md"), encoding="utf-8").read()
        routes = ctx[ctx.find("## (d)"):] if "## (d)" in ctx else ""
        fi = inv["features"][fid]
        invl = "\n".join(f"- {c}" + (" [supports a covered step]" if c in fi["covered"] else "")
                         + (" [carries a rule]" if c in fi.get("rule", []) else "")
                         + (" [shared]" if c in inv["shared"] else "") for c in fi["components"]) or "(none)"
        if fid in cov.get("no_coverage", []):
            mode = COVERAGE_NONE
        else:
            labels = "\n".join(f"- {sid}: {lab}" + (" [lowered by the inventory check]" if sid in cov.get("downgraded", {}) else "")
                               for sid, lab in cov["scenarios"].items() if sid.split(".")[0] == fid)
            mode = fill(COVERAGE_LABELS, LABELS=labels)
        evs = evidence_texts(work, fid)
        out.append((fid, fill(SYNTHESIS, FEATURE_ID=fid, COVERAGE_INSTRUCTIONS=mode, NAMING_RULES=NAMING_RULES,
                              GUIDE_FORMAT=GUIDE_FORMAT, STEP_RULES=STEP_RULES, SYNTH_RULES=SYNTH_RULES, TRACE_RULES=TRACE_RULES,
                              GLOSSARY=gl, FEATURE_LIST=feature_list(data), FEATURE_TITLE=f["title"],
                              FEATURE_GHERKIN=f["gherkin"], INVENTORY=invl, SHARED_UNITS=units, SHARED_GUIDE=shared,
                              EVIDENCE="\n".join(f"## Evidence {k}\n{split_reference_only(v)[0]}" for k, v in evs.items()),
                              REFERENCE_ONLY=reference_only_block(evs),
                              CATALOG_LINES=catalog_lines(map_dir, _models_of(work, map_dir, fi["components"], [fid])),
                              ROUTES_AND_DEPENDENCIES=routes, REFERENCE_NAMES=banned)))
    return out


GUIDE_TITLES = ["Feature objective and coverage", "Libraries and their roles", "Structural pattern", "Core components",
                "Call flow", "Implementation steps", "Differences and pitfalls"]


def declared_classes(work, guide_dir):
    """Facts for the coherence check, by script: per base class, the classes declared in the code of section 4 of each
    guide (SHARED first), with the guide. Only bases declared in two or more guides, or classes declared in two or more
    guides, are listed."""
    data = _load(os.path.join(work, "features.json"))
    by_base = {}
    for gid in ["SHARED"] + [f["id"] for f in data["features"]]:
        gp = os.path.join(guide_dir, f"{gid}.md")
        if not os.path.exists(gp):
            continue
        s4 = section(open(gp, encoding="utf-8").read(), GUIDE_TITLES[3], GUIDE_TITLES) or ""
        code = "\n".join(re.findall(r"```(?:python)?\n(.*?)```", s4, re.S))
        for name, bases in re.findall(r"^\s*class\s+(\w+)\s*(?:\(([^)]*)\))?\s*:", code, re.M):
            if name == "Meta":
                continue
            for base in [x.strip().split(".")[-1] for x in (bases or "").split(",") if x.strip()] or ["(no base)"]:
                by_base.setdefault(base, {}).setdefault(name, set()).add(gid)
    out = []
    for base, classes in sorted(by_base.items()):
        guides = {g for gs in classes.values() for g in gs}
        if len(guides) < 2:
            continue
        out.append(f"- {base}: " + "; ".join(f"{n} ({', '.join(sorted(gs))})" for n, gs in sorted(classes.items())))
    return "\n".join(out) or "(none)"


def build_coherence(work, guide_dir):
    """One prompt: SHARED section 4, section 6 of every feature guide and the declared classes."""
    data = _load(os.path.join(work, "features.json"))
    sp = os.path.join(guide_dir, "SHARED.md")
    shared = open(sp, encoding="utf-8").read() if os.path.exists(sp) else ""
    steps = []
    for f in data["features"]:
        gp = os.path.join(guide_dir, f"{f['id']}.md")
        if os.path.exists(gp):
            s6 = section(open(gp, encoding="utf-8").read(), GUIDE_TITLES[5], GUIDE_TITLES) or "(no section 6)"
            steps.append(f"## {f['id']} - {f['title']}\n{s6.strip()}")
    return fill(COHERENCE, REQUIREMENTS=open(os.path.join(work, "requirements.md"), encoding="utf-8").read(),
                SHARED_SECTION_4=(section(shared, GUIDE_TITLES[3], GUIDE_TITLES) or "(none)").strip(),
                STEPS="\n\n".join(steps) or "(none)", DECLARED_CLASSES=declared_classes(work, guide_dir))


def build_shared_check(work, map_dir, guide_dir):
    """One prompt: SHARED against the requirements (a no-op when there is no SHARED guide)."""
    sp = os.path.join(guide_dir, "SHARED.md")
    if not os.path.exists(sp):
        return NO_SHARED
    return fill(SHARED_CHECK, NAMING_RULES=NAMING_RULES, GUIDE_FORMAT=GUIDE_FORMAT,
                REQUIREMENTS=open(os.path.join(work, "requirements.md"), encoding="utf-8").read(),
                GLOSSARY=open(os.path.join(work, "glossary.md"), encoding="utf-8").read(),
                SHARED_GUIDE=open(sp, encoding="utf-8").read(),
                REFERENCE_NAMES=", ".join(reference_names(work, map_dir)) or "(none)")


def build_reviews(work, map_dir, guide_dir):
    """One review prompt per feature guide (its conflicts, and the guide against its scenarios), plus one for SHARED
    when a conflict names it."""
    data = _load(os.path.join(work, "features.json"))
    conflicts = _load(os.path.join(work, "conflicts.json"), {"conflicts": []})["conflicts"]
    sp = os.path.join(guide_dir, "SHARED.md")
    shared = open(sp, encoding="utf-8").read() if os.path.exists(sp) else "(no SHARED guide)"
    banned = ", ".join(reference_names(work, map_dir)) or "(none)"

    def listed(gid):
        mine = [c for c in conflicts if gid in c.get("features", [])]
        return "\n".join(f"- {c['entity']}: {c['conflict']} Resolution: {c['resolution']} (guides: {', '.join(c['features'])})"
                         for c in mine)
    out = []
    if os.path.exists(sp) and listed("SHARED"):
        out.append(("SHARED", fill(SHARED_REVIEW, NAMING_RULES=NAMING_RULES, GUIDE_FORMAT=GUIDE_FORMAT, CONFLICTS=listed("SHARED"),
                                   SHARED_GUIDE=shared, REQUIREMENTS=open(os.path.join(work, "requirements.md"), encoding="utf-8").read(),
                                   REFERENCE_NAMES=banned)))
    for f in data["features"]:
        gp = os.path.join(guide_dir, f"{f['id']}.md")
        if not os.path.exists(gp):
            continue
        out.append((f["id"], fill(REVIEW, FEATURE_ID=f["id"], NAMING_RULES=NAMING_RULES, GUIDE_FORMAT=GUIDE_FORMAT,
                                  STEP_RULES=STEP_RULES, CONFLICTS=listed(f["id"]) or "(none)", GUIDE=open(gp, encoding="utf-8").read(),
                                  FEATURE_TITLE=f["title"], FEATURE_GHERKIN=f["gherkin"], FEATURE_LIST=feature_list(data),
                                  SHARED_GUIDE=shared, REFERENCE_NAMES=banned)))
    return out
