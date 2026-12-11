"""CLI & Interactive REPL for the Lumen programming language."""
from __future__ import annotations

import sys
from pathlib import Path

from lumen.interpreter import Interpreter, LumenRuntimeError, format_value
from lumen.lexer import LexError
from lumen.parser import ParseError


def repl() -> None:
    interp = Interpreter()
    print("Lumen v1.0 — type :quit to exit")
    while True:
        try:
            line = input("lumen> ")
        except (EOFError, KeyboardInterrupt):
            print()
            break
        if line.strip() in (":quit", ":q", "exit"):
            break
        if not line.strip():
            continue
        try:
            res = interp.run(line)
            if res is not None:
                print("=>", format_value(res))
        except (LexError, ParseError, LumenRuntimeError) as err:
            print(err, file=sys.stderr)


def main() -> None:
    if len(sys.argv) > 1:
        source = Path(sys.argv[1]).read_text(encoding="utf-8")
        interp = Interpreter()
        try:
            interp.run(source)
        except (LexError, ParseError, LumenRuntimeError) as err:
            print(err, file=sys.stderr)
            sys.exit(1)
    else:
        repl()


if __name__ == "__main__":
    main()
