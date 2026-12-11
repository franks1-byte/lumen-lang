# Lumen — A Dynamic Programming Language Interpreter

A complete programming language (**Lexer → Recursive-Descent Parser → AST → Tree-Walking Interpreter**) implemented in pure Python 3.11+ with **zero dependencies**.

## Language Features

- **Lexical scoping & first-class closures** (`fn` declarations & anonymous functions)
- **Data types**: integers, floats, strings (with escapes), booleans, `nil`, lists `[...]`, maps `{k: v}` with `.dot` & `[index]` access
- **Control flow**: `if / else if / else`, `while`, `for x in iterable`, `break`, `continue`, `return`
- **Builtins**: `print`, `len`, `push`, `pop`, `range`, `map`, `filter`, `keys`, `str`, `int`, `float`, `sqrt`, `abs`
- **Diagnostics**: line & column numbers on lex, parse, and runtime errors
- **Interactive REPL** and script runner

## Run

```bash
python main.py                  # start interactive REPL
python main.py examples.lm      # run a script
python -m unittest discover -s tests -v
```
