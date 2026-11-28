# agents/documenter/logic.py
"""Deterministic check that documentation did not change program logic."""

import ast

_DOC_HOLDERS = (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)


def _strip_docstrings(tree: ast.AST) -> ast.AST:
    """Remove leading docstring statements (a bare ``pass`` replaces an empty body)."""
    for node in ast.walk(tree):
        if not isinstance(node, _DOC_HOLDERS) or not node.body:
            continue
        first = node.body[0]
        if (
            isinstance(first, ast.Expr)
            and isinstance(first.value, ast.Constant)
            and isinstance(first.value.value, str)
        ):
            node.body = node.body[1:] or [ast.Pass()]
    return tree


def logic_unchanged(before: str, after: str) -> bool:
    """True if both sources parse and differ only in docstrings and comments."""
    try:
        left = ast.dump(_strip_docstrings(ast.parse(before)))
        right = ast.dump(_strip_docstrings(ast.parse(after)))
    except (SyntaxError, ValueError):
        return False
    return left == right