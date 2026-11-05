"""Edge functions of the retrieval workflow, (yaml_instance/retrieval_mapping.yaml).

ChatDev calls each one as `function(message_text, global_state)` on an edge and replaces the message with the return
value. All data goes through files in <session>/retrieval/; the messages carry only the next prompt (or a JSON list
of prompts for a `map` edge) or a short signal.

When a function fails, ChatDev would log the error and let the ORIGINAL message through
(runtime/edge/processors/function_processor.py). To stop the workflow instead, every function here catches the error,
appends it to work/errors.log and returns None, which drops the message: the next node does not run.
"""
import datetime
import functools
import json
import traceback

from functions.edge_processor import _retrieval_mapping as mapping
from functions.edge_processor import _retrieval_pipeline as pipe
from functions.edge_processor import _retrieval_prompts as prompts

EXPLORATION_CAP = 20  # exploration calls per scenario


def _log_error(P, step, exc):
    try:
        with open(P.w("errors.log"), "a", encoding="utf-8") as fh:
            fh.write(f"[{datetime.datetime.now().isoformat(timespec='seconds')}] {step}: {type(exc).__name__}: {exc}\n")
            fh.write(traceback.format_exc() + "\n")
    except Exception:
        pass


def _guarded(fn):
    @functools.wraps(fn)
    def wrapper(data, _context):
        P = None
        try:
            P = pipe.Paths(_context)
            return fn(P, data or "")
        except Exception as exc:
            if P is not None:
                _log_error(P, fn.__name__, exc)
            print(f"[retrieval] {fn.__name__} failed: {type(exc).__name__}: {exc}")
            return None
    return wrapper


def _save_prompt(P, name, text):
    pipe.write(P.w("prompts", f"{name}.md"), text)


def _items(pairs, prefix, P):
    for key, text in pairs:
        _save_prompt(P, f"{prefix}_{key}", text)
    return json.dumps({"items": [t for _, t in pairs]}, ensure_ascii=False)


# Edge USER -> Retrieval Glossary
@_guarded
def retrieval_prepare(P, data):
    """Clones the reference (backend folder only), builds map/, splits the requirements and returns the glossary prompt."""
    v = P.vars
    for k in ("REF_REPO_URL", "REF_COMMIT", "REF_BACKEND_ROOT"):
        if not v.get(k):
            raise RuntimeError(f"YAML var {k} is empty")
    pipe.prepare_requirements(P, data)
    head = mapping.clone_reference(v["REF_REPO_URL"], v["REF_COMMIT"], v["REF_BACKEND_ROOT"], P.repo)
    summary = mapping.map_repository(str(P.backend()), str(P.map), head[:9])
    pipe.dump_json(P.w("map_summary.json"), {"commit": head, **summary})
    text = prompts.build_glossary(str(P.work))
    _save_prompt(P, "glossary", text)
    return text


# Edge Retrieval Glossary -> Retrieval Concept Profiles (map)
@_guarded
def retrieval_profiles_list(P, data):
    """Checks that the glossary was saved (tool save_glossary) and returns one profile prompt per feature."""
    if not P.w("glossary.md").exists():
        raise RuntimeError("Retrieval Glossary did not save the glossary (tool save_glossary); see work/tool_log.jsonl")
    return _items(prompts.build_concept_profiles(str(P.work)), "profiles", P)


# Edge Profiles Collector -> Retrieval Concept Matching (map)
@_guarded
def retrieval_matching_list(P, data):
    """Checks that the profiles of every feature were saved (tool save_profiles) and returns one matching prompt per
    feature (profiles + whole model catalog)."""
    pipe.require_saved(P, "profiles", "Retrieval Concept Profiles", "save_profiles")
    return _items(prompts.build_concept_matching(str(P.work), str(P.map)), "matching", P)


# Edge Concepts Collector -> Retrieval Explorer (map, one at a time)
@_guarded
def retrieval_explorer_list(P, data):
    """Adds the reference equivalents to the glossary, computes each feature context and returns one explorer prompt
    per scenario, in the order of the requirements."""
    pipe.require_saved(P, "concepts", "Retrieval Concept Matching", "save_concepts")
    pipe.merge_glossary(P)
    feats = pipe.load_json(P.w("features.json"))["features"]
    for f in feats:
        mp = pipe.load_json(P.w("concepts", f"{f['id']}.json"))
        pipe.feature_context(str(P.map), str(P.backend()), mp, P.w("context", f"{f['id']}.md"))
    pairs = prompts.build_explorers(str(P.work), cap=EXPLORATION_CAP)
    pipe.dump_json(P.w("explorer_list.json"), [{"feature": pipe.feature_of(sid), "scenario": sid} for sid, _ in pairs])
    return _items(pairs, "explorer", P)


# Edge Explorer Collector -> Retrieval Shared Units
@_guarded
def retrieval_inventory(P, data):
    """Inventory and coverage from the evidence; returns the SHARED prompt."""
    pipe.inventory(P)
    text = prompts.build_shared(str(P.work))
    _save_prompt(P, "shared", text)
    return text


# Edge Retrieval Shared Units -> Retrieval Synthesis (map, one at a time)
@_guarded
def retrieval_synthesis_list(P, data):
    """Returns one synthesis prompt per feature."""
    return _items(prompts.build_syntheses(str(P.work), str(P.map), str(P.guide)), "synthesis", P)


# Edge Synthesis Collector -> Retrieval Done
@_guarded
def retrieval_finalize(P, data):
    """Guide index, read-only guides, checksums; returns a summary for the interface."""
    r = pipe.finalize(P)
    errors = P.w("errors.log").read_text(encoding="utf-8") if P.w("errors.log").exists() else ""
    lines = [f"Retrieval finished. Guides in {P.guide}:", "- " + ", ".join(r["guides"])]
    if r["missing"]:
        lines.append("- missing: " + ", ".join(r["missing"]))
    if r["out_of_standard"]:
        lines.append("- out of standard: " + ", ".join(r["out_of_standard"]))
    if errors:
        lines.append(f"- errors were logged in {P.w('errors.log')}")
    return "\n".join(lines)
