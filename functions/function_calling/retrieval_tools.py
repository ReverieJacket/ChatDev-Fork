"""Tools of the retrieval workflow, (yaml_instance/retrieval_mapping.yaml).

Exploration tools (read-only; used by Retrieval Explorer): list_models, list_repository_structure,
search_keyword_include_code, view_file_content, view_class_details, view_function_details, find_references,
find_dependencies, list_routes and orm_usage. Every one needs `scenario`; at most 20 counted calls per scenario.
Evidence tools (not counted): read_evidence, save_evidence (Retrieval Explorer).
Guide tool: save_guide (Retrieval Shared Units, Retrieval Synthesis).
Save tools of the first nodes: save_glossary (Retrieval Glossary), save_profiles (Retrieval Concept Profiles),
save_concepts (Retrieval Concept Matching). Coherence: save_conflicts (Retrieval Coherence Check).
The logic lives in _retrieval_tools_core.py; the leading underscore keeps it out of the tool catalog.
"""
from typing import Annotated, Any, Dict, List, Optional

from utils.function_catalog import ParamMeta
from functions.function_calling import _retrieval_tools_core as core

Scenario = Annotated[str, ParamMeta(description="The scenario id, RFxx.n (required)")]


def list_models(text: Annotated[Optional[str], ParamMeta(description="Optional filter, matched against any part of a catalog line")] = None,
                scenario: Scenario = "",
                _context: Dict[str, Any] | None = None, **_ignored) -> str:
    """Model catalog (name, file, bases, fields with type and relation target), filtered by text in any part of the line."""
    return core.run_exploration("list_models", _context, scenario, text=text)


def list_repository_structure(path: Annotated[Optional[str], ParamMeta(description="Optional path prefix")] = None,
                              scenario: Scenario = "",
                              _context: Dict[str, Any] | None = None, **_ignored) -> str:
    """Files of the repository (or under a path prefix)."""
    return core.run_exploration("list_repository_structure", _context, scenario, path=path)


def search_keyword_include_code(keyword_or_code: Annotated[str, ParamMeta(description="Text to search, literal and case-insensitive")],
                                query_intent: Annotated[Optional[str], ParamMeta(description="What the search is for")] = None,
                                scenario: Scenario = "",
                                _context: Dict[str, Any] | None = None, **_ignored) -> str:
    """Literal, case-insensitive search in all files of the map."""
    return core.run_exploration("search_keyword_include_code", _context, scenario, keyword_or_code=keyword_or_code, query_intent=query_intent)


def view_file_content(file_path: Annotated[str, ParamMeta(description="Path relative to the backend root")],
                      query_intent: Annotated[Optional[str], ParamMeta(description="What the reading is for")] = None,
                      scenario: Scenario = "",
                      _context: Dict[str, Any] | None = None, **_ignored) -> str:
    """Content of a file. Python files above 8000 tokens are reduced by AST to signatures."""
    return core.run_exploration("view_file_content", _context, scenario, file_path=file_path, query_intent=query_intent)


def view_class_details(class_id: Annotated[str, ParamMeta(description="'path/file.py#Class'")],
                       scenario: Scenario = "",
                       _context: Dict[str, Any] | None = None, **_ignored) -> str:
    """Source of a class (with decorators) plus what it uses and who uses it in the graph. Above 8000 tokens the body is reduced by AST to signatures."""
    return core.run_exploration("view_class_details", _context, scenario, class_id=class_id)


def view_function_details(function_id: Annotated[str, ParamMeta(description="'path/file.py#func' or 'path/file.py#Class.method'")],
                          scenario: Scenario = "",
                          _context: Dict[str, Any] | None = None, **_ignored) -> str:
    """Source of a function or method (with decorators) plus what it uses and who uses it in the graph."""
    return core.run_exploration("view_function_details", _context, scenario, function_id=function_id)


def view_symbols(ids: Annotated[List[str], ParamMeta(description="Up to 10 ids to read in one call: 'path/file.py#Class', 'path/file.py#func', 'path/file.py#Class.method' or a file path")],
                 scenario: Scenario = "",
                 _context: Dict[str, Any] | None = None, **_ignored) -> str:
    """Read several classes, functions or files in one call, each shown as view_class_details, view_function_details or view_file_content would show it. Each id counts as one exploration call and gets its own call number."""
    return core.run_view_symbols(_context, scenario, ids)


def find_references(symbol_id: Annotated[str, ParamMeta(description="'path/file.py#Name' or 'path/file.py#Class.method'")],
                    scenario: Scenario = "",
                    _context: Dict[str, Any] | None = None, **_ignored) -> str:
    """Who uses the symbol: calls, framework links (DRF attributes, signals, settings, templates) and references by name."""
    return core.run_exploration("find_references", _context, scenario, symbol_id=symbol_id)


def find_dependencies(symbol_id: Annotated[str, ParamMeta(description="'path/file.py#Name' or 'path/file.py#Class.method'")],
                      scenario: Scenario = "",
                      _context: Dict[str, Any] | None = None, **_ignored) -> str:
    """What the symbol uses: calls, framework links and references by name; for modules, also imports."""
    return core.run_exploration("find_dependencies", _context, scenario, symbol_id=symbol_id)


def list_routes(pattern: Annotated[str, ParamMeta(description="Text contained in the route path or in the handler id")],
                scenario: Scenario = "",
                _context: Dict[str, Any] | None = None, **_ignored) -> str:
    """HTTP routes whose path or handler contains the text."""
    return core.run_exploration("list_routes", _context, scenario, pattern=pattern)


def orm_usage(symbol_prefix: Annotated[Optional[str], ParamMeta(description="Optional prefix of the symbol id, e.g. 'path/file.py#Class'")] = None,
              table: Annotated[Optional[str], ParamMeta(description="Optional text contained in the table name")] = None,
              scenario: Scenario = "",
              _context: Dict[str, Any] | None = None, **_ignored) -> str:
    """Which functions use which database tables (filter by symbol prefix and/or table text)."""
    return core.run_exploration("orm_usage", _context, scenario, symbol_prefix=symbol_prefix, table=table)


def read_evidence(scenario: Scenario,
                  other_scenario: Annotated[Optional[str], ParamMeta(description="Optional: another scenario of the same feature, to read in full")] = None,
                  _context: Dict[str, Any] | None = None, **_ignored) -> str:
    """Evidence already saved for other scenarios of the same feature. Without other_scenario: a summary of each saved evidence (traceability lines and component ids). With other_scenario: that evidence in full."""
    return core.run_logged("read_evidence", _context, core.read_evidence, scenario=scenario, other_scenario=other_scenario)


def save_evidence(scenario: Scenario,
                  traceability: Annotated[List[Dict[str, Any]], ParamMeta(description="One object per Gherkin step of the scenario: {\"step\": <number, from 1>, \"status\": \"covered\" | \"partial\" | \"not covered\" | \"not verified\", \"components\": [\"path/file.py#Name\", ...], \"calls\": [<call number>, ...], \"note\": \"<what the code shows>\"}")],
                  components: Annotated[str, ParamMeta(description="Markdown: for each confirmed component, its id (path/file.py#Name), a one-line role and its signature as seen")],
                  flow: Annotated[str, ParamMeta(description="Markdown: how the components communicate in this scenario")],
                  differences: Annotated[str, ParamMeta(description="Markdown, one bullet per item, each starting with [requirement only], [reference only] or [pitfall]")],
                  not_verified: Annotated[Optional[str], ParamMeta(description="One line: what was not verified")] = None,
                  _context: Dict[str, Any] | None = None, **_ignored) -> str:
    """Save the evidence of this scenario. The tool writes each step's text and fills, from the call log, the calls that opened the components of covered and partial steps. Refuses with the reasons if a step is missing or a rule is broken (up to 3 times); after that it saves marked as out of standard."""
    return core.run_logged("save_evidence", _context, lambda P, **a: core.save_evidence(_context, **a), scenario=scenario,
                           traceability=traceability, components=components, flow=flow, differences=differences,
                           not_verified=not_verified or "")


def save_guide(item: Annotated[str, ParamMeta(description="'SHARED' or a feature id (RFxx)")],
               content: Annotated[str, ParamMeta(description="The guide, in markdown, with the 7 sections; no names, paths or routes of the reference")],
               trace: Annotated[Optional[List[Dict[str, Any]]], ParamMeta(description="One object per component of the inventory: {\"reference\": \"<inventory id>\", \"shared_unit\": \"<exact SHARED unit name>\"}, {\"reference\": \"<inventory id>\", \"unit\": \"<exact title of a section 4 unit of this guide>\"} or {\"reference\": \"<inventory id>\", \"dropped\": \"<concrete reason>\"}. When revising a saved guide, omit it to keep the saved one")] = None,
               _context: Dict[str, Any] | None = None, **_ignored) -> str:
    """Save a guide: item 'SHARED' or a feature id (RFxx), with the trace from the reference components to the units of the guide (kept outside the guide). Refuses with the reasons if a check fails (up to 3 times); after that it saves marked as out of standard."""
    return core.run_logged("save_guide", _context, lambda P, **a: core.save_guide(_context, **a), item=item, content=content,
                           trace=trace)


def save_glossary(content: Annotated[str, ParamMeta(description="The glossary, one entry per line: '- <requirement term> → `<Identifier>` [<kind>]: <definition>'")],
                  _context: Dict[str, Any] | None = None, **_ignored) -> str:
    """Save the glossary. Refuses with the reasons if an entry is not in the format or an identifier repeats (up to 3 times); after that it saves marked as out of standard."""
    return core.run_logged("save_glossary", _context, core.save_glossary, content=content)


def save_profiles(feature: Annotated[str, ParamMeta(description="The code of the request, given in the prompt (RFxx-xxxxxx); copy it exactly")],
                  entities: Annotated[List[Dict[str, Any]], ParamMeta(description="One object per entity: {\"entity\": <glossary identifier>, \"profile\": <text>, \"contains\": [<glossary identifier>, ...]}")],
                  _context: Dict[str, Any] | None = None, **_ignored) -> str:
    """Save the entity profiles of one feature. Refuses with the reasons if the code is not the one of this prompt, if an entity is not a glossary identifier or if a field is missing (up to 3 times for content); after that it saves marked as out of standard."""
    return core.run_logged("save_profiles", _context, core.save_profiles, feature=feature, entities=entities)


def save_concepts(entities: Annotated[List[Dict[str, Any]], ParamMeta(description="One object per entity: {\"entity\": <name as in the profiles>, \"candidates\": [{\"model_id\": \"path#Class\" or \"no match\", \"confidence\": \"high\" | \"medium\" | \"low\" | \"no match\", \"evidence\": \"...\", \"mismatch\": \"...\"}]}")],
                  _context: Dict[str, Any] | None = None, **_ignored) -> str:
    """Save the candidate models of every entity of the requirements. Refuses with the reasons if an entity has no item, if a model is not in the catalog or if a field is missing (up to 3 times); after that it saves marked as out of standard."""
    return core.run_logged("save_concepts", _context, core.save_concepts, entities=entities)


def save_conflicts(conflicts: Annotated[List[Dict[str, Any]], ParamMeta(description="One object per conflict: {\"features\": [\"SHARED\" or \"RFxx\", ...] (the guides to change), \"entity\": \"<glossary identifier or rule>\", \"conflict\": \"...\", \"resolution\": \"...\"}; an empty list if there is none")],
                   _context: Dict[str, Any] | None = None, **_ignored) -> str:
    """Save the conflicts found between the implementation steps of the guides, each with the resolution to apply."""
    return core.run_logged("save_conflicts", _context, core.save_conflicts, conflicts=conflicts)
