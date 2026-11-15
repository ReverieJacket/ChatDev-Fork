"""Edge functions of the retrieval workflow, choice of the reference (yaml_instance/retrieval_candidate.yaml).

ChatDev calls each one as `function(message_text, global_state)` on an edge and replaces the message with the return
value. Data goes through files in <session>/retrieval/candidate/; messages carry only the next prompt (or a JSON list of
prompts for a `map` edge) or a short signal. Each function first checks that the previous step saved its file. On any
error it appends the reason to candidate/errors.log and returns None, which drops the message: the next node does not run
(without this, ChatDev would let the original message through, runtime/edge/processors/function_processor.py).
"""
import functools
import json
import re
import traceback

from functions.edge_processor import _candidate_core as core
from functions.edge_processor._retrieval_prompts import parse_requirements


class StepError(RuntimeError):
    pass


def _guarded(fn):
    @functools.wraps(fn)
    def wrapper(data, _context):
        P = None
        try:
            P = core.CPaths(_context)
            return fn(P, data or "")
        except Exception as exc:
            if P is not None:
                core.log_error(P, fn.__name__, f"{type(exc).__name__}: {exc}" +
                               ("" if isinstance(exc, StepError) else "\n" + traceback.format_exc()))
            print(f"[candidate] {fn.__name__} stopped the workflow: {type(exc).__name__}: {exc}")
            return None
    return wrapper


def _prompt(P, name, text):
    core.write(P.c("prompts", f"{name}.md"), text)
    return text


def _require(cond, msg):
    if not cond:
        raise StepError(msg)


# Step 0 — edge USER -> Candidate Features
def _requirements_only(task):
    """The task up to the end of its last ```gherkin block. Whatever comes after the last block (for example API
    conventions) is not a functional requirement: the retrieval does not use it; the development agents still receive
    the whole task from USER."""
    end = -1
    for m in re.finditer(r"```gherkin\n.*?```", task, re.S):
        end = m.end()
    return task[:end].rstrip() if end > 0 else task.strip()


@_guarded
def candidate_prepare(P, data):
    """Saves the task (requirements) and returns the A1 prompt with the requirements."""
    _, feats = parse_requirements(data)
    _require(feats, "no ```gherkin block with 'Feature: RFxx - title' found in the task")
    reqs = _requirements_only(data)
    left_out = len(data.strip()) - len(reqs)
    core.progress(f"A: requirements saved: {len(feats)} feature(s), {len(reqs)} chars"
                  + (f"; {left_out} chars after the last gherkin block are left out of the retrieval" if left_out > 0 else ""))
    core.write(P.c("requirements.md"), reqs)
    return _prompt(P, "features", core.A1_PROMPT + "\n\n# Requirements\n\n" + reqs)


# Edge Candidate Features -> Candidate Keywords
@_guarded
def candidate_keywords_list(P, data):
    """Checks the features (A1) and returns the A2 prompt with the summaries."""
    intent = core.load_json(P.c("intent.json"), {})
    _require(intent.get("features"), "Candidate Features did not save the features (tool save_features)")
    return _prompt(P, "keywords", core.A2_PROMPT + "\n\nFeature summaries:\n" + core.summaries_block(intent))


# Edge Candidate Keywords -> Candidate Topics
@_guarded
def candidate_topics_list(P, data):
    """Checks the keywords (A2) and returns the A3 prompt with the summaries and the keywords."""
    intent = core.load_json(P.c("intent.json"), {})
    _require(intent.get("keywords"), "Candidate Keywords did not save the keywords (tool save_keywords)")
    return _prompt(P, "topics", core.A3_PROMPT + "\n\nFeature summaries:\n" + core.summaries_block(intent) +
                   "\n\nChosen keywords:\n" + "\n".join(intent["keywords"]))


# Edge Candidate Topics -> Candidate Glossary: steps B1-B3 and C1 (no LLM between them)
@_guarded
def candidate_search_and_map(P, data):
    """GitHub search (B1-B3), clone and catalog of the first 3 (C1); returns the glossary prompt (C2). B and C1 come
    before C2 so the workflow stops without spending tokens when no candidate is found."""
    intent = core.load_json(P.c("intent.json"), {})
    _require(intent.get("category_topics"), "Candidate Topics did not save the topics (tool save_topics)")
    gh = core.GH(); log = {}
    queries = core.b1_queries(intent, log)
    passed = core.b2_search_and_filter(gh, queries, log)
    cands = core.b3_verify_and_rank(gh, passed, log)
    core.dump_json(P.c("candidates.json"), {"candidates": cands})
    core.dump_json(P.c("b_log.json"), log)
    _require(cands, f"B done: candidate/candidates.json (0 candidates; {len(passed)} passed Q >= {core.Q_MIN}). "
                    "The workflow ends here.")
    mapped, failed = core.c1_map_candidates(P, gh, cands)
    _require(mapped, "C1: no candidate could be cloned and mapped: " + "; ".join(f"{f['repo']} ({f['reason']})" for f in failed))
    reqs = open(P.c("requirements.md"), encoding="utf-8").read()
    return _prompt(P, "glossary", core.C2_PROMPT + "\n\n# Requirements\n\n" + reqs)


# Edge Candidate Glossary -> Candidate Mapping (map, one instance per candidate)
@_guarded
def candidate_mapping_list(P, data):
    """Checks the glossary (C2) and returns one mapping prompt per mapped candidate."""
    gl = core.load_json(P.c("glossary.json"))
    _require(gl and gl.get("concepts"), "Candidate Glossary did not save the glossary (tool save_candidate_glossary)")
    gtext = json.dumps({"concepts": gl["concepts"]}, ensure_ascii=False, indent=1)
    items = []
    for m in core.load_json(P.c("mapped.json"))["mapped"]:
        catalog = open(P.c(m["map_dir"], "catalog.txt"), encoding="utf-8").read()
        text = (core.C3_PROMPT + f"\n\n# Repository\n\n{m['repo']}\n\n# Glossary\n\n{gtext}\n\n"
                f"# Model catalog of {m['repo']}\n\n{catalog}")
        core.write(P.c("prompts", f"mapping_{core.slug(m['repo'])}.md"), text)
        items.append(text)
    return json.dumps({"items": items}, ensure_ascii=False)


# Edge Mapping Collector -> Candidate Done: steps C4 and D
@_guarded
def candidate_select(P, data):
    """Checks the mappings (C3), computes the weighted coverage (C4), chooses the reference (D), moves its clone to
    retrieval/repo/ and writes selection.json and selection_record.md."""
    mapped = core.load_json(P.c("mapped.json"))["mapped"]
    missing = [m["repo"] for m in mapped if not P.c("mapping", f"{core.slug(m['repo'])}.json").exists()]
    _require(not missing, "Candidate Mapping did not save the mapping (tool save_mapping) for: " + ", ".join(missing))
    coverage = core.c4_coverage(P, mapped)
    for repo, c in sorted(coverage.items(), key=lambda kv: -kv[1]["weighted_total"]):
        core.progress(f"C4: weighted coverage of {repo}: {c['weighted_total']} of {c['max']} "
                      f"({c['concepts_covered']} of {c['concepts']} concepts)")
    sel = core.d_select(P, mapped, coverage)
    core.progress(f"D: selected {sel['repo']} @ {sel['commit'][:7]} (decided by {sel['decided_by']})")
    lines = [f"D done: candidate/selection.json ({sel['repo']} @ {sel['commit'][:7]}, {sel['backend_root']}); "
             f"decided by {sel['decided_by']}"]
    lines += [f"- {r}: weighted coverage {c['weighted_total']} of {c['max']}" for r, c in coverage.items()]
    if P.c("errors.log").exists():
        lines.append(f"- errors were logged in {P.c('errors.log')}")
    return "\n".join(lines)
