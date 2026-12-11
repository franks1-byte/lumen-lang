"""Tree-walking interpreter for Lumen with lexical closures and builtins."""
from __future__ import annotations

import math
from typing import Any, Callable

from .ast_nodes import (
    Assign,
    Binary,
    Block,
    BreakStmt,
    Call,
    ContinueStmt,
    ExprStmt,
    FnExpr,
    ForStmt,
    IfStmt,
    Index,
    LetStmt,
    ListLit,
    Literal,
    Logical,
    MapLit,
    ReturnStmt,
    Unary,
    Var,
    WhileStmt,
)
from .lexer import Lexer
from .parser import Parser


class LumenRuntimeError(Exception):
    def __init__(self, message: str, line: int = 0, col: int = 0) -> None:
        loc = f"[line {line}:{col}] " if line else ""
        super().__init__(f"{loc}Runtime error: {message}")


class _ReturnSignal(Exception):
    def __init__(self, value: Any) -> None:
        self.value = value


class _BreakSignal(Exception):
    pass


class _ContinueSignal(Exception):
    pass


class Environment:
    def __init__(self, parent: Environment | None = None) -> None:
        self.parent = parent
        self.values: dict[str, Any] = {}

    def define(self, name: str, value: Any) -> None:
        self.values[name] = value

    def get(self, name: str, line: int = 0, col: int = 0) -> Any:
        if name in self.values:
            return self.values[name]
        if self.parent is not None:
            return self.parent.get(name, line, col)
        raise LumenRuntimeError(f"Undefined variable '{name}'", line, col)

    def assign(self, name: str, value: Any, line: int = 0, col: int = 0) -> None:
        if name in self.values:
            self.values[name] = value
            return
        if self.parent is not None:
            self.parent.assign(name, value, line, col)
            return
        raise LumenRuntimeError(f"Undefined variable '{name}'", line, col)


class LumenFunction:
    def __init__(self, decl: FnExpr, closure: Environment) -> None:
        self.decl = decl
        self.closure = closure

    def call(self, interp: Interpreter, args: list[Any], line: int, col: int) -> Any:
        if len(args) != len(self.decl.params):
            raise LumenRuntimeError(
                f"Expected {len(self.decl.params)} argument(s), got {len(args)}", line, col
            )
        env = Environment(self.closure)
        for param, arg in zip(self.decl.params, args):
            env.define(param, arg)
        try:
            interp._exec_block(self.decl.body, env)
        except _ReturnSignal as sig:
            return sig.value
        return None

    def __repr__(self) -> str:
        return f"<fn {self.decl.name or 'anonymous'}>"


class BuiltinFunction:
    def __init__(self, name: str, arity: int | None, fn: Callable[..., Any]) -> None:
        self.name = name
        self.arity = arity
        self.fn = fn

    def call(self, interp: Interpreter, args: list[Any], line: int, col: int) -> Any:
        if self.arity is not None and len(args) != self.arity:
            raise LumenRuntimeError(f"'{self.name}' expects {self.arity} arg(s), got {len(args)}", line, col)
        return self.fn(interp, *args)

    def __repr__(self) -> str:
        return f"<builtin {self.name}>"


def format_value(val: Any) -> str:
    if val is None:
        return "nil"
    if isinstance(val, bool):
        return "true" if val else "false"
    if isinstance(val, list):
        return "[" + ", ".join(format_value(v) for v in val) + "]"
    if isinstance(val, dict):
        items = ", ".join(f"{k}: {format_value(v)}" for k, v in val.items())
        return "{" + items + "}"
    return str(val)


class Interpreter:
    def __init__(self, output_fn: Callable[[str], None] = print) -> None:
        self.globals = Environment()
        self.output_fn = output_fn
        self._install_builtins()

    def _install_builtins(self) -> None:
        def b_print(_interp: Interpreter, *args: Any) -> None:
            self.output_fn(" ".join(format_value(a) for a in args))

        def b_len(_interp: Interpreter, x: Any) -> int:
            if isinstance(x, (str, list, dict)):
                return len(x)
            raise LumenRuntimeError(f"len() not supported for {type(x).__name__}")

        def b_push(_interp: Interpreter, lst: Any, val: Any) -> list[Any]:
            if not isinstance(lst, list):
                raise LumenRuntimeError("push() expects a list")
            lst.append(val)
            return lst

        def b_pop(_interp: Interpreter, lst: Any) -> Any:
            if not isinstance(lst, list) or not lst:
                raise LumenRuntimeError("pop() expects a non-empty list")
            return lst.pop()

        def b_range(_interp: Interpreter, *args: Any) -> list[int]:
            if len(args) == 1:
                return list(range(int(args[0])))
            if len(args) == 2:
                return list(range(int(args[0]), int(args[1])))
            if len(args) == 3:
                return list(range(int(args[0]), int(args[1]), int(args[2])))
            raise LumenRuntimeError("range() takes 1 to 3 arguments")

        def b_map(_interp: Interpreter, lst: Any, fn: Any) -> list[Any]:
            if not isinstance(lst, list) or not hasattr(fn, "call"):
                raise LumenRuntimeError("map() expects (list, fn)")
            return [fn.call(self, [x], 0, 0) for x in lst]

        def b_filter(_interp: Interpreter, lst: Any, fn: Any) -> list[Any]:
            if not isinstance(lst, list) or not hasattr(fn, "call"):
                raise LumenRuntimeError("filter() expects (list, fn)")
            return [x for x in lst if self._truthy(fn.call(self, [x], 0, 0))]

        def b_keys(_interp: Interpreter, m: Any) -> list[Any]:
            if not isinstance(m, dict):
                raise LumenRuntimeError("keys() expects a map")
            return list(m.keys())

        builtins = {
            "print": BuiltinFunction("print", None, b_print),
            "len": BuiltinFunction("len", 1, b_len),
            "push": BuiltinFunction("push", 2, b_push),
            "pop": BuiltinFunction("pop", 1, b_pop),
            "range": BuiltinFunction("range", None, b_range),
            "map": BuiltinFunction("map", 2, b_map),
            "filter": BuiltinFunction("filter", 2, b_filter),
            "keys": BuiltinFunction("keys", 1, b_keys),
            "str": BuiltinFunction("str", 1, lambda _i, x: format_value(x)),
            "int": BuiltinFunction("int", 1, lambda _i, x: int(x)),
            "float": BuiltinFunction("float", 1, lambda _i, x: float(x)),
            "sqrt": BuiltinFunction("sqrt", 1, lambda _i, x: math.sqrt(x)),
            "abs": BuiltinFunction("abs", 1, lambda _i, x: abs(x)),
        }
        for name, fn in builtins.items():
            self.globals.define(name, fn)

    def run(self, source: str, env: Environment | None = None) -> Any:
        tokens = Lexer(source).tokenize()
        stmts = Parser(tokens).parse()
        target_env = env or self.globals
        last = None
        for stmt in stmts:
            last = self._exec(stmt, target_env)
        return last

    def _truthy(self, val: Any) -> bool:
        return bool(val)

    def _exec(self, stmt: Any, env: Environment) -> Any:
        if isinstance(stmt, ExprStmt):
            return self._eval(stmt.expr, env)
        if isinstance(stmt, LetStmt):
            val = self._eval(stmt.initializer, env)
            env.define(stmt.name, val)
            return val
        if isinstance(stmt, Block):
            self._exec_block(stmt, Environment(env))
            return None
        if isinstance(stmt, IfStmt):
            if self._truthy(self._eval(stmt.condition, env)):
                self._exec_block(stmt.then_branch, Environment(env))
            elif stmt.else_branch is not None:
                self._exec_block(stmt.else_branch, Environment(env))
            return None
        if isinstance(stmt, WhileStmt):
            while self._truthy(self._eval(stmt.condition, env)):
                try:
                    self._exec_block(stmt.body, Environment(env))
                except _ContinueSignal:
                    continue
                except _BreakSignal:
                    break
            return None
        if isinstance(stmt, ForStmt):
            it = self._eval(stmt.iterable, env)
            if not isinstance(it, (list, str, dict)):
                raise LumenRuntimeError(f"Cannot iterate over {type(it).__name__}")
            for item in it:
                loop_env = Environment(env)
                loop_env.define(stmt.var_name, item)
                try:
                    self._exec_block(stmt.body, loop_env)
                except _ContinueSignal:
                    continue
                except _BreakSignal:
                    break
            return None
        if isinstance(stmt, ReturnStmt):
            val = self._eval(stmt.value, env) if stmt.value is not None else None
            raise _ReturnSignal(val)
        if isinstance(stmt, BreakStmt):
            raise _BreakSignal()
        if isinstance(stmt, ContinueStmt):
            raise _ContinueSignal()
        raise LumenRuntimeError(f"Unknown statement {type(stmt).__name__}")

    def _exec_block(self, block: Block, env: Environment) -> None:
        for stmt in block.statements:
            self._exec(stmt, env)

    def _eval(self, expr: Any, env: Environment) -> Any:
        if isinstance(expr, Literal):
            return expr.value
        if isinstance(expr, Var):
            return env.get(expr.name, expr.line, expr.col)
        if isinstance(expr, ListLit):
            return [self._eval(e, env) for e in expr.elements]
        if isinstance(expr, MapLit):
            return {self._eval(k, env): self._eval(v, env) for k, v in expr.pairs}
        if isinstance(expr, FnExpr):
            return LumenFunction(expr, env)
        if isinstance(expr, Unary):
            right = self._eval(expr.right, env)
            if expr.op == "-":
                return -right
            if expr.op == "not":
                return not self._truthy(right)
        if isinstance(expr, Logical):
            left = self._eval(expr.left, env)
            if expr.op == "or":
                return left if self._truthy(left) else self._eval(expr.right, env)
            return self._eval(expr.right, env) if self._truthy(left) else left
        if isinstance(expr, Binary):
            return self._eval_binary(expr, env)
        if isinstance(expr, Assign):
            val = self._eval(expr.value, env)
            if isinstance(expr.target, Var):
                env.assign(expr.target.name, val, expr.line, expr.col)
            elif isinstance(expr.target, Index):
                obj = self._eval(expr.target.obj, env)
                idx = self._eval(expr.target.index, env)
                obj[idx] = val
            return val
        if isinstance(expr, Index):
            obj = self._eval(expr.obj, env)
            idx = self._eval(expr.index, env)
            try:
                return obj[idx]
            except Exception as exc:
                raise LumenRuntimeError(f"Index error: {exc}", expr.line, expr.col)
        if isinstance(expr, Call):
            callee = self._eval(expr.callee, env)
            args = [self._eval(a, env) for a in expr.args]
            if not hasattr(callee, "call"):
                raise LumenRuntimeError(f"Object {format_value(callee)!r} is not callable", expr.line, expr.col)
            return callee.call(self, args, expr.line, expr.col)
        raise LumenRuntimeError(f"Unknown expression {type(expr).__name__}")

    def _eval_binary(self, expr: Binary, env: Environment) -> Any:
        left = self._eval(expr.left, env)
        right = self._eval(expr.right, env)
        op = expr.op
        try:
            if op == "+":
                return left + right
            if op == "-":
                return left - right
            if op == "*":
                return left * right
            if op == "/":
                if right == 0:
                    raise LumenRuntimeError("Division by zero", expr.line, expr.col)
                return left / right
            if op == "%":
                return left % right
            if op == "==":
                return left == right
            if op == "!=":
                return left != right
            if op == "<":
                return left < right
            if op == "<=":
                return left <= right
            if op == ">":
                return left > right
            if op == ">=":
                return left >= right
        except LumenRuntimeError:
            raise
        except Exception as exc:
            raise LumenRuntimeError(str(exc), expr.line, expr.col)
        raise LumenRuntimeError(f"Unknown operator {op}", expr.line, expr.col)
