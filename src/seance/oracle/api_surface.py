"""Public API surface extraction + diff (FR-05).

Pure AST: given a package tree and its public module files, produce a sorted,
stable list of surface entries (functions with signatures, classes with bases
and public methods, module-level constants). The API diff between corpse and
candidate must be empty for SAFE_TO_FORK.
"""

from __future__ import annotations

import ast
from pathlib import Path


def _signature(node: ast.FunctionDef | ast.AsyncFunctionDef) -> str:
    a = node.args
    names = [arg.arg for arg in a.posonlyargs + a.args]
    if a.vararg:
        names.append("*" + a.vararg.arg)
    elif a.kwonlyargs:
        names.append("*")
    names += [arg.arg for arg in a.kwonlyargs]
    if a.kwarg:
        names.append("**" + a.kwarg.arg)
    defaults = len(a.defaults) + len(a.kw_defaults)
    tail = ""
    if defaults:
        shown = min(defaults, len(names))
        names = names[:-shown] + [f"{n}=" for n in names[-shown:]]
    return "(" + ", ".join(names) + ")" + tail


def _module_entries(tree: Path, module_file: str) -> list[str]:
    entries: list[str] = []
    try:
        module = ast.parse((tree / module_file).read_text(errors="replace"))
    except (OSError, SyntaxError):
        return entries
    for node in module.body:
        if isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef) and not node.name.startswith("_"):
            entries.append(f"def {node.name}{_signature(node)}")
        elif isinstance(node, ast.ClassDef) and not node.name.startswith("_"):
            bases = ",".join(ast.unparse(b) for b in node.bases)
            entries.append(f"class {node.name}({bases})" if bases else f"class {node.name}")
            for sub in node.body:
                if isinstance(sub, ast.FunctionDef | ast.AsyncFunctionDef) and not sub.name.startswith("_"):
                    entries.append(f"class {node.name}::{sub.name}{_signature(sub)}")
                elif isinstance(sub, ast.Assign):
                    for t in sub.targets:
                        if isinstance(t, ast.Name) and not t.id.startswith("_"):
                            entries.append(f"class {node.name}::{t.id} (constant)")
        elif isinstance(node, ast.Assign):
            for t in node.targets:
                if isinstance(t, ast.Name) and not t.id.startswith("_"):
                    entries.append(f"{t.id} (constant)")
    return entries


def public_surface(tree: Path, module_files: list[str]) -> list[str]:
    """Sorted public surface of a package tree."""
    entries: list[str] = []
    for mf in module_files:
        entries.extend(_module_entries(tree, mf))
    return sorted(entries)


def api_diff(old_tree: Path, candidate_tree: Path, module_files: list[str]) -> list[str]:
    """Human-readable public-API changes between corpse and candidate."""
    old = set(public_surface(old_tree, module_files))
    new = set(public_surface(candidate_tree, module_files))
    removed = sorted(old - new)
    added = sorted(new - old)
    return [f"removed: {e}" for e in removed] + [f"added: {e}" for e in added]
