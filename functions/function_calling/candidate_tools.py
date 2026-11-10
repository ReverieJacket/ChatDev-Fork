"""Save tools of the retrieval workflow, choice of the reference (yaml_instance/retrieval_candidate.yaml).

save_features (Candidate Features, A1), save_keywords (Candidate Keywords, A2), save_topics (Candidate Topics, A3),
save_candidate_glossary (Candidate Glossary, C2) and save_mapping (Candidate Mapping, C3). Each writes its file in
retrieval/candidate/. No check of content: the tools refuse only what
would break the next step (types, required fields, ids that do not exist), up to 3 times; after that they save marked
as out of standard and log it in candidate/errors.log. Helper names start with "_" so ChatDev does not list them as tools.
"""
import datetime
import json
from typing import Annotated, Any, Dict, List

from utils.function_catalog import ParamMeta
from functions.edge_processor import _candidate_core as core

MAX_REFUSALS = core.MAX_REFUSALS


def _refuse_or_save(P, key, tool, errs, save):
    st = core.load_json(P.c("save_refusals.json"), {})
    if errs and st.get(key, 0) < MAX_REFUSALS:
        st[key] = st.get(key, 0) + 1; core.dump_json(P.c("save_refusals.json"), st)
        return f"REFUSED (attempt {st[key]} of {MAX_REFUSALS}). Fix and call {tool} again:\n- " + "\n- ".join(errs)
    if errs:
        core.log_error(P, tool, f"saved OUT OF STANDARD after {MAX_REFUSALS} refusals: " + "; ".join(errs)[:1500])
    return save(bool(errs))


def _run(tool, ctx, fn, **args):
    """Runs a save tool and appends one line per call to candidate/tool_log.jsonl: time, tool, arguments and answer
    (including the reasons of a refusal)."""
    P = None
    try:
        P = core.CPaths(ctx)
        out = fn(P, **args)
    except Exception as e:
        out = f"ERROR: {type(e).__name__}: {e}"
    if P is not None:
        try:
            with open(P.c("tool_log.jsonl"), "a", encoding="utf-8") as fh:
                fh.write(json.dumps({"t": datetime.datetime.now().isoformat(timespec="seconds"), "tool": tool,
                                     "args": args, "result": out}, ensure_ascii=False, default=str) + "\n")
        except Exception:
            pass
    return out


def _merge_intent(P, fields):
    intent = core.load_json(P.c("intent.json"), {})
    intent.update(fields)
    core.dump_json(P.c("intent.json"), intent)


def _save_features(P, features):
    ids = core.requirement_ids(P); errs, seen = [], set()
    if not isinstance(features, list) or not features:
        errs.append("features must be a non-empty list of objects {id, summary, weight, why}"); features = []
    for i, f in enumerate(features, 1):
        if not isinstance(f, dict):
            errs.append(f"item {i} is not an object"); continue
        fid = f.get("id")
        if fid not in ids:
            errs.append(f"item {i}: id '{fid}' is not a feature id of the requirements ({', '.join(ids)})")
        elif fid in seen:
            errs.append(f"feature {fid} appears more than once")
        seen.add(fid)
        if not isinstance(f.get("summary"), str) or not f["summary"].strip():
            errs.append(f"{fid}: missing summary")
        if not isinstance(f.get("weight"), int) or f["weight"] not in (1, 2, 3):
            errs.append(f"{fid}: weight must be the integer 1, 2 or 3")
        if not isinstance(f.get("why"), str) or not f["why"].strip():
            errs.append(f"{fid}: missing why")

    def save(oos):
        _merge_intent(P, {"features": features, **({"features_out_of_standard": True} if oos else {})})
        missing = [x for x in ids if x not in seen]
        return f"features saved ({len(features)} of {len(ids)})" + (" (out of standard)" if oos else "") + \
            (f"; not in the reply: {', '.join(missing)}" if missing else "")
    return _refuse_or_save(P, "features", "save_features", errs, save)


def _str_list(x):
    return isinstance(x, list) and x and all(isinstance(i, str) and i.strip() for i in x)


def _save_keywords(P, description, keywords):
    errs = []
    if not isinstance(description, str) or not description.strip():
        errs.append("description must be a non-empty string")
    if not _str_list(keywords):
        errs.append("keywords must be a non-empty list of strings")

    def save(oos):
        _merge_intent(P, {"description": description, "keywords": keywords})
        return f"keywords saved ({len(keywords or [])})" + (" (out of standard)" if oos else "")
    return _refuse_or_save(P, "keywords", "save_keywords", errs, save)


def _save_topics(P, category_topics):
    errs = [] if _str_list(category_topics) else ["category_topics must be a non-empty list of strings"]

    def save(oos):
        _merge_intent(P, {"category_topics": [t.strip().lower() for t in category_topics or []]})
        return f"topics saved ({len(category_topics or [])})" + (" (out of standard)" if oos else "")
    return _refuse_or_save(P, "topics", "save_topics", errs, save)


def _save_glossary(P, concepts):
    ids = set(core.requirement_ids(P)); errs, seen = [], set()
    if not isinstance(concepts, list) or not concepts:
        errs.append("concepts must be a non-empty list of objects {id, definition, features}"); concepts = []
    for i, c in enumerate(concepts, 1):
        if not isinstance(c, dict):
            errs.append(f"item {i} is not an object"); continue
        cid = c.get("id")
        if not isinstance(cid, str) or not cid.strip():
            errs.append(f"item {i}: missing id"); continue
        if cid in seen:
            errs.append(f"concept '{cid}' appears more than once")
        seen.add(cid)
        if not isinstance(c.get("definition"), str) or not c["definition"].strip():
            errs.append(f"{cid}: missing definition")
        fs = c.get("features")
        if not _str_list(fs):
            errs.append(f"{cid}: features must be a non-empty list of feature ids (RFxx)")
        else:
            bad = [x for x in fs if x not in ids]
            if bad:
                errs.append(f"{cid}: {', '.join(bad)} not a feature id of the requirements")

    def save(oos):
        core.dump_json(P.c("glossary.json"), {"concepts": concepts, **({"out_of_standard": True} if oos else {})})
        return f"glossary saved ({len(concepts)} concepts)" + (" (out of standard)" if oos else "")
    return _refuse_or_save(P, "glossary", "save_candidate_glossary", errs, save)


def _save_mapping(P, repo, concepts):
    mapped = {m["repo"] for m in core.load_json(P.c("mapped.json"), {"mapped": []})["mapped"]}
    if repo not in mapped:
        return f"REFUSED: repo '{repo}' is not one of the mapped candidates ({', '.join(sorted(mapped))}). Use the repo named in the message."
    gl = {c["id"] for c in core.load_json(P.c("glossary.json"), {"concepts": []})["concepts"]}
    key = f"mapping:{repo}"; errs, seen = [], set()
    if not isinstance(concepts, list) or not concepts:
        errs.append("concepts must be a non-empty list of objects {id, covered, model, fields}"); concepts = []
    for i, c in enumerate(concepts, 1):
        if not isinstance(c, dict):
            errs.append(f"item {i} is not an object"); continue
        cid = c.get("id")
        if cid not in gl:
            errs.append(f"item {i}: id '{cid}' is not a glossary concept"); continue
        if cid in seen:
            errs.append(f"concept '{cid}' appears more than once")
        seen.add(cid)
        if not isinstance(c.get("covered"), bool):
            errs.append(f"{cid}: covered must be true or false")

    def save(oos):
        missing = sorted(gl - seen)
        core.dump_json(P.c("mapping", f"{core.slug(repo)}.json"),
                       {"repo": repo, "concepts": concepts, "not_in_reply": missing, **({"out_of_standard": True} if oos else {})})
        return f"mapping saved for {repo}" + (" (out of standard)" if oos else "") + \
            (f"; {len(missing)} concept(s) not in the reply count as not covered" if missing else "")
    return _refuse_or_save(P, key, "save_mapping", errs, save)


# --------------------------------------------------------------------------------------------------------------------
# Tools
# --------------------------------------------------------------------------------------------------------------------
def save_features(features: Annotated[List[Dict[str, Any]], ParamMeta(description="One object per feature: {\"id\": \"RFxx\", \"summary\": <text>, \"weight\": 1|2|3, \"why\": <one line>}")],
                  _context: Dict[str, Any] | None = None, **_ignored) -> str:
    """Save the summary and weight of every feature. Refuses with the reasons if an id is not a feature of the requirements or a field is missing (up to 3 times)."""
    return _run("save_features", _context, _save_features, features=features)


def save_keywords(description: Annotated[str, ParamMeta(description="The paragraph describing the typical workflow of a user")],
                  keywords: Annotated[List[str], ParamMeta(description="The keywords taken from the description")],
                  _context: Dict[str, Any] | None = None, **_ignored) -> str:
    """Save the workflow description and the keywords."""
    return _run("save_keywords", _context, _save_keywords, description=description, keywords=keywords)


def save_topics(category_topics: Annotated[List[str], ParamMeta(description="The GitHub topics")],
                _context: Dict[str, Any] | None = None, **_ignored) -> str:
    """Save the GitHub topics."""
    return _run("save_topics", _context, _save_topics, category_topics=category_topics)


def save_candidate_glossary(concepts: Annotated[List[Dict[str, Any]], ParamMeta(description="One object per concept: {\"id\": <English identifier>, \"definition\": <one line>, \"features\": [\"RFxx\", ...]}")],
                            _context: Dict[str, Any] | None = None, **_ignored) -> str:
    """Save the glossary of domain concepts. Refuses with the reasons if a concept repeats, a field is missing or a feature id does not exist (up to 3 times)."""
    return _run("save_candidate_glossary", _context, _save_glossary, concepts=concepts)


def save_mapping(repo: Annotated[str, ParamMeta(description="The repository named in the message, owner/name")],
                 concepts: Annotated[List[Dict[str, Any]], ParamMeta(description="One object per glossary concept: {\"id\", \"covered\": true|false, \"model\": <model name or null>, \"fields\": [<field>, ...]}")],
                 _context: Dict[str, Any] | None = None, **_ignored) -> str:
    """Save which glossary concepts the repository's data models cover. Refuses with the reasons if the repo is not a mapped candidate, an id is not a glossary concept or covered is not true/false (up to 3 times)."""
    return _run("save_mapping", _context, _save_mapping, repo=repo, concepts=concepts)
