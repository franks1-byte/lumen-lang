"""Unit tests for the Lumen language interpreter."""
import unittest

from lumen.interpreter import Interpreter, LumenRuntimeError
from lumen.lexer import LexError
from lumen.parser import ParseError


def run_capture(code: str) -> list[str]:
    out: list[str] = []
    interp = Interpreter(output_fn=out.append)
    interp.run(code)
    return out


class LumenTest(unittest.TestCase):
    def test_arithmetic_and_precedence(self) -> None:
        self.assertEqual(run_capture("print(2 + 3 * 4 - 1)"), ["13"])
        self.assertEqual(run_capture("print((2 + 3) * 4)"), ["20"])

    def test_closures_and_lexical_scope(self) -> None:
        code = """
        fn make_counter(start) {
            let count = start
            return fn() {
                count = count + 1
                return count
            }
        }
        let c1 = make_counter(10)
        let c2 = make_counter(0)
        print(c1(), c1(), c2())
        """
        self.assertEqual(run_capture(code), ["11 12 1"])

    def test_recursion_quicksort(self) -> None:
        code = """
        fn qsort(arr) {
            if len(arr) <= 1 { return arr }
            let pivot = arr[0]
            let rest = []
            for i in range(1, len(arr)) { push(rest, arr[i]) }
            let left = filter(rest, fn(x) { return x < pivot })
            let right = filter(rest, fn(x) { return x >= pivot })
            let out = []
            for x in qsort(left) { push(out, x) }
            push(out, pivot)
            for x in qsort(right) { push(out, x) }
            return out
        }
        print(qsort([5, 1, 8, 3, 2, 9, 4]))
        """
        self.assertEqual(run_capture(code), ["[1, 2, 3, 4, 5, 8, 9]"])

    def test_loops_break_continue_and_maps(self) -> None:
        code = """
        let user = {name: "Ada", scores: [10, 20, 30]}
        user.scores[1] = 25
        let total = 0
        for s in user.scores {
            if s == 25 { continue }
            total = total + s
        }
        print(user.name, total)
        """
        self.assertEqual(run_capture(code), ["Ada 40"])

    def test_errors_report_line_numbers(self) -> None:
        with self.assertRaises(LumenRuntimeError) as ctx:
            run_capture("let x = 1\nprint(missing)")
        self.assertIn("line 2", str(ctx.exception))

        with self.assertRaises(ParseError):
            run_capture("if true { print(1)")

        with self.assertRaises(LexError):
            run_capture('let s = "unterminated')


if __name__ == "__main__":
    unittest.main()
