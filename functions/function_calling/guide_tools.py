"""Tool of the development agents to read the implementation guides (yaml_instance/ChatDev_v1.1-Retrieval.yaml).

The guides are written by the retrieval phase to <session>/retrieval/guide/: index.md, SHARED.md and one RFxx.md per
feature. The tool only reads.
"""
import re
from pathlib import Path
from typing import Annotated, Any, Dict, List

from utils.function_catalog import ParamMeta

MAX_ITEMS = 3
_ITEM_RE = re.compile(r"^(index|SHARED|RF\d+)$")


def _normalize(item: str) -> str:
    text = str(item).strip()
    if text.lower().endswith(".md"):
        text = text[:-3]
    if text.lower() == "index":
        return "index"
    if text.lower() == "shared":
        return "SHARED"
    return text.upper()


def read_guide(items: Annotated[List[str], ParamMeta(description="Up to 3 guides to read in one call: 'index', 'SHARED' or a feature id such as 'RF05'")],
               _context: Dict[str, Any] | None = None, **_ignored) -> str:
    """Read implementation guides in full, with all their sections: 'index' (glossary and the list of guides with the coverage of each scenario), 'SHARED' (units used by several features) or the guide of a feature (RFxx). Read the guide of a feature before you write, change or check its code."""
    gd = (_context or {}).get("graph_directory")
    if not gd:
        return "ERROR: the guides are not available in this workflow."
    guide_dir = Path(gd) / "retrieval" / "guide"
    if isinstance(items, str):
        items = [items]
    wanted = [_normalize(i) for i in (items or [])]
    available = sorted(p.stem for p in guide_dir.glob("*.md")) if guide_dir.exists() else []
    if not wanted:
        return "ERROR: give at least one item. Available: " + ", ".join(available)
    parts = []
    for item in wanted[:MAX_ITEMS]:
        path = guide_dir / f"{item}.md"
        if not _ITEM_RE.match(item) or not path.exists():
            parts.append(f"# Guide {item}\n\nNOT FOUND. Available: " + ", ".join(available))
            continue
        parts.append(f"# Guide {item}\n\n" + path.read_text(encoding="utf-8").strip())
    if len(wanted) > MAX_ITEMS:
        parts.append(f"NOT READ (at most {MAX_ITEMS} guides per call): " + ", ".join(wanted[MAX_ITEMS:]))
    return "\n\n".join(parts) + "\n"
