"""Tokenizer / Lexer for Lumen with line & column tracking."""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum, auto


class TokenType(Enum):
    # Literals
    NUMBER = auto()
    STRING = auto()
    IDENT = auto()

    # Keywords
    LET = auto()
    FN = auto()
    RETURN = auto()
    IF = auto()
    ELSE = auto()
    WHILE = auto()
    FOR = auto()
    IN = auto()
    TRUE = auto()
    FALSE = auto()
    NIL = auto()
    AND = auto()
    OR = auto()
    NOT = auto()
    BREAK = auto()
    CONTINUE = auto()

    # Punctuation & Operators
    LPAREN = auto()
    RPAREN = auto()
    LBRACE = auto()
    RBRACE = auto()
    LBRACKET = auto()
    RBRACKET = auto()
    COMMA = auto()
    COLON = auto()
    DOT = auto()
    SEMICOLON = auto()
    PLUS = auto()
    MINUS = auto()
    STAR = auto()
    SLASH = auto()
    PERCENT = auto()
    EQ = auto()
    EQEQ = auto()
    BANGEQ = auto()
    LT = auto()
    LTEQ = auto()
    GT = auto()
    GTEQ = auto()
    EOF = auto()


KEYWORDS = {
    "let": TokenType.LET,
    "fn": TokenType.FN,
    "return": TokenType.RETURN,
    "if": TokenType.IF,
    "else": TokenType.ELSE,
    "while": TokenType.WHILE,
    "for": TokenType.FOR,
    "in": TokenType.IN,
    "true": TokenType.TRUE,
    "false": TokenType.FALSE,
    "nil": TokenType.NIL,
    "and": TokenType.AND,
    "or": TokenType.OR,
    "not": TokenType.NOT,
    "break": TokenType.BREAK,
    "continue": TokenType.CONTINUE,
}


@dataclass(frozen=True)
class Token:
    type: TokenType
    lexeme: str
    literal: object
    line: int
    col: int


class LexError(Exception):
    def __init__(self, message: str, line: int, col: int) -> None:
        super().__init__(f"[line {line}:{col}] Lex error: {message}")
        self.line = line
        self.col = col


class Lexer:
    def __init__(self, source: str) -> None:
        self.source = source
        self.tokens: list[Token] = []
        self.start = 0
        self.current = 0
        self.line = 1
        self.col = 1
        self.start_col = 1

    def tokenize(self) -> list[Token]:
        while not self._at_end():
            self.start = self.current
            self.start_col = self.col
            self._scan_token()
        self.tokens.append(Token(TokenType.EOF, "", None, self.line, self.col))
        return self.tokens

    def _at_end(self) -> bool:
        return self.current >= len(self.source)

    def _advance(self) -> str:
        ch = self.source[self.current]
        self.current += 1
        if ch == "\n":
            self.line += 1
            self.col = 1
        else:
            self.col += 1
        return ch

    def _peek(self, offset: int = 0) -> str:
        idx = self.current + offset
        return "\0" if idx >= len(self.source) else self.source[idx]

    def _match(self, expected: str) -> bool:
        if self._at_end() or self.source[self.current] != expected:
            return False
        self._advance()
        return True

    def _add(self, ttype: TokenType, literal: object = None) -> None:
        text = self.source[self.start : self.current]
        self.tokens.append(Token(ttype, text, literal, self.line, self.start_col))

    def _scan_token(self) -> None:
        ch = self._advance()
        single = {
            "(": TokenType.LPAREN,
            ")": TokenType.RPAREN,
            "{": TokenType.LBRACE,
            "}": TokenType.RBRACE,
            "[": TokenType.LBRACKET,
            "]": TokenType.RBRACKET,
            ",": TokenType.COMMA,
            ":": TokenType.COLON,
            ".": TokenType.DOT,
            ";": TokenType.SEMICOLON,
            "+": TokenType.PLUS,
            "-": TokenType.MINUS,
            "*": TokenType.STAR,
            "%": TokenType.PERCENT,
        }
        if ch in single:
            self._add(single[ch])
        elif ch == "/":
            if self._match("/"):
                while not self._at_end() and self._peek() != "\n":
                    self._advance()
            else:
                self._add(TokenType.SLASH)
        elif ch == "=":
            self._add(TokenType.EQEQ if self._match("=") else TokenType.EQ)
        elif ch == "!":
            if self._match("="):
                self._add(TokenType.BANGEQ)
            else:
                raise LexError("Unexpected '!' (use 'not' for logical negation)", self.line, self.start_col)
        elif ch == "<":
            self._add(TokenType.LTEQ if self._match("=") else TokenType.LT)
        elif ch == ">":
            self._add(TokenType.GTEQ if self._match("=") else TokenType.GT)
        elif ch in (" ", "\r", "\t", "\n"):
            return
        elif ch == "#":
            while not self._at_end() and self._peek() != "\n":
                self._advance()
        elif ch in ('"', "'"):
            self._string(ch)
        elif ch.isdigit():
            self._number()
        elif ch.isalpha() or ch == "_":
            self._identifier()
        else:
            raise LexError(f"Unexpected character {ch!r}", self.line, self.start_col)

    def _string(self, quote: str) -> None:
        chars: list[str] = []
        escapes = {"n": "\n", "t": "\t", "r": "\r", "\\": "\\", '"': '"', "'": "'"}
        while not self._at_end() and self._peek() != quote:
            ch = self._advance()
            if ch == "\\":
                if self._at_end():
                    raise LexError("Unterminated escape sequence", self.line, self.col)
                esc = self._advance()
                chars.append(escapes.get(esc, esc))
            else:
                chars.append(ch)
        if self._at_end():
            raise LexError("Unterminated string", self.line, self.start_col)
        self._advance()
        self._add(TokenType.STRING, "".join(chars))

    def _number(self) -> None:
        while self._peek().isdigit():
            self._advance()
        is_float = False
        if self._peek() == "." and self._peek(1).isdigit():
            is_float = True
            self._advance()
            while self._peek().isdigit():
                self._advance()
        text = self.source[self.start : self.current]
        self._add(TokenType.NUMBER, float(text) if is_float else int(text))

    def _identifier(self) -> None:
        while self._peek().isalnum() or self._peek() == "_":
            self._advance()
        text = self.source[self.start : self.current]
        ttype = KEYWORDS.get(text, TokenType.IDENT)
        lit = True if ttype == TokenType.TRUE else False if ttype == TokenType.FALSE else None
        self._add(ttype, lit)
