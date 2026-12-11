"""AST node definitions for Lumen."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class Literal:
    value: Any


@dataclass(frozen=True)
class Var:
    name: str
    line: int
    col: int


@dataclass(frozen=True)
class Unary:
    op: str
    right: Any
    line: int
    col: int


@dataclass(frozen=True)
class Binary:
    left: Any
    op: str
    right: Any
    line: int
    col: int


@dataclass(frozen=True)
class Logical:
    left: Any
    op: str
    right: Any


@dataclass(frozen=True)
class Assign:
    target: Any  # Var or Index
    value: Any
    line: int
    col: int


@dataclass(frozen=True)
class Call:
    callee: Any
    args: list[Any]
    line: int
    col: int


@dataclass(frozen=True)
class ListLit:
    elements: list[Any]


@dataclass(frozen=True)
class MapLit:
    pairs: list[tuple[Any, Any]]


@dataclass(frozen=True)
class Index:
    obj: Any
    index: Any
    line: int
    col: int


@dataclass(frozen=True)
class FnExpr:
    name: str | None
    params: list[str]
    body: Block


@dataclass(frozen=True)
class ExprStmt:
    expr: Any


@dataclass(frozen=True)
class LetStmt:
    name: str
    initializer: Any


@dataclass(frozen=True)
class Block:
    statements: list[Any]


@dataclass(frozen=True)
class IfStmt:
    condition: Any
    then_branch: Block
    else_branch: Block | None


@dataclass(frozen=True)
class WhileStmt:
    condition: Any
    body: Block


@dataclass(frozen=True)
class ForStmt:
    var_name: str
    iterable: Any
    body: Block


@dataclass(frozen=True)
class ReturnStmt:
    value: Any | None


@dataclass(frozen=True)
class BreakStmt:
    pass


@dataclass(frozen=True)
class ContinueStmt:
    pass
