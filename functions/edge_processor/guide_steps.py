"""Edge functions that deliver the implementation guides to the development agents
(yaml_instance/ChatDev_v1.1-Retrieval.yaml).

The retrieval phase leaves one guide per feature in <session>/retrieval/guide/ (index.md, SHARED.md and RFxx.md, each
guide with seven numbered sections). The functions here build, for each group of agents, one message with the guide
index, the SHARED guide and the sections of every feature guide that the group needs. The message is delivered on an
edge that leaves `Retrieval Done` with keep_message, the same way the task reaches the agents, so every call of the
agent carries it.

Packages (sections of each guide, in order):
    coding    2 3 4 5 6   Programmer Coding
    complete  2 4 5 6     Programmer Code Complete
    fix       4 5 6       Programmer Code Review, Programmer Test Modification
    review    4 6 7       Code Reviewer, Programmer Test Error Summary
    index     (none)      Software Test Engineer: the index only

Every package is also written in reduced levels to <session>/retrieval/delivery/<package>_<level>.md. Level 0 is the
package above; each further level drops one more section, in the order of `cuts`. Sections 4 and 6 are never dropped.
When the model provider refuses a call because the context is full, the agent executor replaces the message with the
next level and repeats the call (runtime/node/executor/agent_executor.py). The first line of the message carries the
package and the level for that purpose.

ChatDev lets the original message through when an edge function fails. To avoid delivering the wrong text, every
function here catches its errors: the delivery functions return None (the message is dropped) and `guide_gate`
returns None too, which stops the workflow before the coding phase.
"""
import functools
import re
import threading
from pathlib import Path

MARKER = "<<IMPLEMENTATION GUIDES package={package} level={level}>>"

SECTION_TITLES = {
    1: "Feature objective and coverage",
    2: "Libraries and their roles",
    3: "Structural pattern",
    4: "Core components",
    5: "Call flow",
    6: "Implementation steps",
    7: "Differences and pitfalls",
}

PACKAGES = {
    "coding": {"sections": [2, 3, 4, 5, 6], "cuts": [5, 3, 2]},
    "complete": {"sections": [2, 4, 5, 6], "cuts": [5, 2]},
    "fix": {"sections": [4, 5, 6], "cuts": [5]},
    "review": {"sections": [4, 6, 7], "cuts": []},
    "index": {"sections": [], "cuts": []},
}

_SECTION_RE = re.compile(r"(?m)^## (\d)\. .*$")
_FEATURE_FILE_RE = re.compile(r"^RF\d+\.md$")
_BUILD_LOCK = threading.Lock()


class _Paths:
    def __init__(self, ctx):
        gd = (ctx or {}).get("graph_directory")
        if not gd:
            raise RuntimeError("graph_directory missing from the ChatDev context")
        self.root = Path(gd) / "retrieval"
        self.guide = self.root / "guide"
        self.delivery = self.root / "delivery"


def _say(msg):
    print(f"[guides] {msg}", flush=True)


def _read(path):
    return path.read_text(encoding="utf-8")


def _split_sections(text):
    """Returns (preamble, {number: 'heading + body'}) of a guide. A guide without numbered sections has no entries."""
    matches = list(_SECTION_RE.finditer(text))
    if not matches:
        return text.strip(), {}
    sections = {}
    for i, m in enumerate(matches):
        end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
        sections.setdefault(int(m.group(1)), text[m.start():end].strip())
    return text[:matches[0].start()].strip(), sections


def _filtered(text, wanted):
    """The wanted sections of a guide, in order. A guide that does not follow the format is delivered whole."""
    _, sections = _split_sections(text)
    if not sections:
        return text.strip()
    return "\n\n".join(sections[n] for n in wanted if n in sections)


def _feature_files(P):
    return sorted(p for p in P.guide.iterdir() if _FEATURE_FILE_RE.match(p.name))


def _levels(package):
    spec = PACKAGES[package]
    out, current = [list(spec["sections"])], list(spec["sections"])
    for cut in spec["cuts"]:
        current = [n for n in current if n != cut]
        out.append(list(current))
    return out


def _render(P, package, level, sections):
    index = _read(P.guide / "index.md").strip()
    index = re.sub(r"\A# Guide index\s*", "", index)
    lines = [MARKER.format(package=package, level=level), "",
             "# Implementation guides", ""]
    if sections:
        names = ", ".join(f"{n} ({SECTION_TITLES[n]})" for n in sections)
        lines += ["These guides were written for this task, one per feature of the requirements, plus the SHARED guide "
                  "with the units that several features use. They are part of your input: follow them when you write, "
                  "change or check the code of a feature.",
                  f"For every guide this message carries sections {names}. Call `read_guide` to read a guide in full.",
                  ""]
    else:
        lines += ["Guides were written for this task, one per feature of the requirements, plus the SHARED guide with "
                  "the units that several features use. This message carries the guide index. Call `read_guide` with "
                  "'SHARED' or a feature id (for example 'RF05') to read a guide before you change or check the code "
                  "of that feature.", ""]
    lines += ["## Guide index", "", index, ""]
    if sections:
        shared = P.guide / "SHARED.md"
        if shared.exists():
            lines += ["# Guide SHARED", "", _filtered(_read(shared), sections), ""]
        for path in _feature_files(P):
            lines += [f"# Guide {path.stem}", "", _filtered(_read(path), sections), ""]
    return "\n".join(lines).rstrip() + "\n"


def _build(P):
    """Writes every level of every package to retrieval/delivery/ (once per session). Returns the sizes in characters."""
    with _BUILD_LOCK:
        if not (P.guide / "index.md").exists():
            raise RuntimeError(f"{P.guide / 'index.md'} is missing: the retrieval phase did not finish")
        features = _feature_files(P)
        if not features and not (P.guide / "SHARED.md").exists():
            raise RuntimeError(f"no guide found in {P.guide}")
        P.delivery.mkdir(parents=True, exist_ok=True)
        sizes = {}
        for package in PACKAGES:
            for level, sections in enumerate(_levels(package)):
                target = P.delivery / f"{package}_{level}.md"
                if not target.exists():
                    target.write_text(_render(P, package, level, sections), encoding="utf-8", newline="\n")
                sizes[(package, level)] = len(_read(target))
        return sizes, len(features)


def _guarded(fn):
    @functools.wraps(fn)
    def wrapper(data, _context):
        try:
            return fn(_Paths(_context), data or "")
        except Exception as exc:
            _say(f"{fn.__name__} failed: {type(exc).__name__}: {exc}")
            return None
    return wrapper


def _deliver(P, package):
    _build(P)
    return _read(P.delivery / f"{package}_0.md")


# Edge Retrieval Done -> Coding Phase Prompt for Assistant (the edge that starts the development phases)
@_guarded
def guide_gate(P, data):
    """Builds the guide packages and reports their sizes on the terminal. Stops the workflow when there are no guides."""
    sizes, features = _build(P)
    _say(f"{features} feature guide(s) found in {P.guide}; packages written to {P.delivery}")
    for package in PACKAGES:
        levels = [f"level {lv}: {sizes[(package, lv)]} chars" for lv in range(len(_levels(package)))]
        _say(f"package {package}: " + "; ".join(levels))
    return data


# Edges Retrieval Done -> development agent (keep_message, no trigger)
@_guarded
def guide_for_coding(P, data):
    return _deliver(P, "coding")


@_guarded
def guide_for_complete(P, data):
    return _deliver(P, "complete")


@_guarded
def guide_for_fix(P, data):
    return _deliver(P, "fix")


@_guarded
def guide_for_review(P, data):
    return _deliver(P, "review")


@_guarded
def guide_for_index(P, data):
    return _deliver(P, "index")
