"""Recursive-descent parser for Lumen."""
from __future__ import annotations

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
from .lexer import Token, TokenType


class ParseError(Exception):
    def __init__(self, message: str, token: Token) -> None:
        super().__init__(f"[line {token.line}:{token.col}] Parse error at {token.lexeme!r}: {message}")
        self.token = token


class Parser:
    def __init__(self, tokens: list[Token]) -> None:
        self.tokens = tokens
        self.current = 0

    def parse(self) -> list:
        stmts = []
        while not self._at_end():
            stmts.append(self._declaration())
        return stmts

    # ---- Helpers ----
    def _at_end(self) -> bool:
        return self._peek().type == TokenType.EOF

    def _peek(self) -> Token:
        return self.tokens[self.current]

    def _previous(self) -> Token:
        return self.tokens[self.current - 1]

    def _advance(self) -> Token:
        if not self._at_end():
            self.current += 1
        return self._previous()

    def _check(self, ttype: TokenType) -> bool:
        return not self._at_end() and self._peek().type == ttype

    def _match(self, *types: TokenType) -> bool:
        for t in types:
            if self._check(t):
                self._advance()
                return True
        return False

    def _consume(self, ttype: TokenType, message: str) -> Token:
        if self._check(ttype):
            return self._advance()
        raise ParseError(message, self._peek())

    # ---- Declarations & Statements ----
    def _declaration(self):
        if self._match(TokenType.LET):
            return self._let_stmt()
        if self._check(TokenType.FN) and self._peek_next_is_ident():
            self._advance()
            return self._fn_decl()
        return self._statement()

    def _peek_next_is_ident(self) -> bool:
        return self.current + 1 < len(self.tokens) and self.tokens[self.current + 1].type == TokenType.IDENT

    def _let_stmt(self) -> LetStmt:
        name = self._consume(TokenType.IDENT, "Expected variable name").lexeme
        init = Literal(None)
        if self._match(TokenType.EQ):
            init = self._expression()
        self._match(TokenType.SEMICOLON)
        return LetStmt(name, init)

    def _fn_decl(self) -> LetStmt:
        name = self._consume(TokenType.IDENT, "Expected function name").lexeme
        fn_expr = self._fn_body(name)
        return LetStmt(name, fn_expr)

    def _fn_body(self, name: str | None) -> FnExpr:
        self._consume(TokenType.LPAREN, "Expected '('")
        params: list[str] = []
        if not self._check(TokenType.RPAREN):
            while True:
                params.append(self._consume(TokenType.IDENT, "Expected parameter name").lexeme)
                if not self._match(TokenType.COMMA):
                    break
        self._consume(TokenType.RPAREN, "Expected ')'")
        self._consume(TokenType.LBRACE, "Expected '{' before function body")
        return FnExpr(name, params, self._block())

    def _statement(self):
        if self._match(TokenType.IF):
            return self._if_stmt()
        if self._match(TokenType.WHILE):
            return self._while_stmt()
        if self._match(TokenType.FOR):
            return self._for_stmt()
        if self._match(TokenType.RETURN):
            val = None if self._check(TokenType.SEMICOLON) or self._check(TokenType.RBRACE) else self._expression()
            self._match(TokenType.SEMICOLON)
            return ReturnStmt(val)
        if self._match(TokenType.BREAK):
            self._match(TokenType.SEMICOLON)
            return BreakStmt()
        if self._match(TokenType.CONTINUE):
            self._match(TokenType.SEMICOLON)
            return ContinueStmt()
        if self._match(TokenType.LBRACE):
            return self._block()
        expr = self._expression()
        self._match(TokenType.SEMICOLON)
        return ExprStmt(expr)

    def _block(self) -> Block:
        stmts = []
        while not self._check(TokenType.RBRACE) and not self._at_end():
            stmts.append(self._declaration())
        self._consume(TokenType.RBRACE, "Expected '}'")
        return Block(stmts)

    def _if_stmt(self) -> IfStmt:
        cond = self._expression()
        self._consume(TokenType.LBRACE, "Expected '{' after if condition")
        then_b = self._block()
        else_b = None
        if self._match(TokenType.ELSE):
            if self._match(TokenType.IF):
                else_b = Block([self._if_stmt()])
            else:
                self._consume(TokenType.LBRACE, "Expected '{' after else")
                else_b = self._block()
        return IfStmt(cond, then_b, else_b)

    def _while_stmt(self) -> WhileStmt:
        cond = self._expression()
        self._consume(TokenType.LBRACE, "Expected '{' after while condition")
        return WhileStmt(cond, self._block())

    def _for_stmt(self) -> ForStmt:
        var = self._consume(TokenType.IDENT, "Expected loop variable").lexeme
        self._consume(TokenType.IN, "Expected 'in'")
        iterable = self._expression()
        self._consume(TokenType.LBRACE, "Expected '{' after for header")
        return ForStmt(var, iterable, self._block())

    # ---- Expressions (precedence climbing) ----
    def _expression(self):
        return self._assignment()

    def _assignment(self):
        expr = self._or()
        if self._match(TokenType.EQ):
            eq = self._previous()
            val = self._assignment()
            if isinstance(expr, (Var, Index)):
                return Assign(expr, val, eq.line, eq.col)
            raise ParseError("Invalid assignment target", eq)
        return expr

    def _or(self):
        expr = self._and()
        while self._match(TokenType.OR):
            expr = Logical(expr, "or", self._and())
        return expr

    def _and(self):
        expr = self._equality()
        while self._match(TokenType.AND):
            expr = Logical(expr, "and", self._equality())
        return expr

    def _equality(self):
        expr = self._comparison()
        while self._match(TokenType.EQEQ, TokenType.BANGEQ):
            op = self._previous()
            expr = Binary(expr, op.lexeme, self._comparison(), op.line, op.col)
        return expr

    def _comparison(self):
        expr = self._term()
        while self._match(TokenType.LT, TokenType.LTEQ, TokenType.GT, TokenType.GTEQ):
            op = self._previous()
            expr = Binary(expr, op.lexeme, self._term(), op.line, op.col)
        return expr

    def _term(self):
        expr = self._factor()
        while self._match(TokenType.PLUS, TokenType.MINUS):
            op = self._previous()
            expr = Binary(expr, op.lexeme, self._factor(), op.line, op.col)
        return expr

    def _factor(self):
        expr = self._unary()
        while self._match(TokenType.STAR, TokenType.SLASH, TokenType.PERCENT):
            op = self._previous()
            expr = Binary(expr, op.lexeme, self._unary(), op.line, op.col)
        return expr

    def _unary(self):
        if self._match(TokenType.MINUS, TokenType.NOT):
            op = self._previous()
            return Unary(op.lexeme, self._unary(), op.line, op.col)
        return self._postfix()

    def _postfix(self):
        expr = self._primary()
        while True:
            if self._match(TokenType.LPAREN):
                paren = self._previous()
                args = []
                if not self._check(TokenType.RPAREN):
                    while True:
                        args.append(self._expression())
                        if not self._match(TokenType.COMMA):
                            break
                self._consume(TokenType.RPAREN, "Expected ')' after arguments")
                expr = Call(expr, args, paren.line, paren.col)
            elif self._match(TokenType.LBRACKET):
                bracket = self._previous()
                idx = self._expression()
                self._consume(TokenType.RBRACKET, "Expected ']'")
                expr = Index(expr, idx, bracket.line, bracket.col)
            elif self._match(TokenType.DOT):
                dot = self._previous()
                prop = self._consume(TokenType.IDENT, "Expected property name after '.'")
                expr = Index(expr, Literal(prop.lexeme), dot.line, dot.col)
            else:
                break
        return expr

    def _primary(self):
        if self._match(TokenType.NUMBER, TokenType.STRING, TokenType.TRUE, TokenType.FALSE):
            return Literal(self._previous().literal)
        if self._match(TokenType.NIL):
            return Literal(None)
        if self._match(TokenType.IDENT):
            t = self._previous()
            return Var(t.lexeme, t.line, t.col)
        if self._match(TokenType.FN):
            return self._fn_body(None)
        if self._match(TokenType.LPAREN):
            expr = self._expression()
            self._consume(TokenType.RPAREN, "Expected ')'")
            return expr
        if self._match(TokenType.LBRACKET):
            elems = []
            if not self._check(TokenType.RBRACKET):
                while True:
                    elems.append(self._expression())
                    if not self._match(TokenType.COMMA):
                        break
            self._consume(TokenType.RBRACKET, "Expected ']'")
            return ListLit(elems)
        if self._match(TokenType.LBRACE):
            pairs = []
            if not self._check(TokenType.RBRACE):
                while True:
                    if self._check(TokenType.IDENT):
                        k = Literal(self._advance().lexeme)
                    else:
                        k = self._expression()
                    self._consume(TokenType.COLON, "Expected ':' in map literal")
                    v = self._expression()
                    pairs.append((k, v))
                    if not self._match(TokenType.COMMA):
                        break
            self._consume(TokenType.RBRACE, "Expected '}'")
            return MapLit(pairs)
        raise ParseError("Expected expression", self._peek())
