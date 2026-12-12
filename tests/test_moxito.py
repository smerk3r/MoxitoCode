import contextlib
import io
import unittest
from moxito import Interpreter


class MoxitoTests(unittest.TestCase):
    def run_code(self, code):
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            Interpreter().run(code)
        return output.getvalue()

    def test_variables_and_math(self):
        self.assertEqual(self.run_code('пусть x = 2 + 3\nпечатать(x * 2)'), "10\n")

    def test_if_else(self):
        code = 'если 2 > 1:\n    печатать("да")\nиначе:\n    печатать("нет")'
        self.assertEqual(self.run_code(code), "да\n")

    def test_while(self):
        code = 'пусть x = 1\nпока x <= 3:\n    печатать(x)\n    x = x + 1'
        self.assertEqual(self.run_code(code), "1\n2\n3\n")


if __name__ == "__main__":
    unittest.main()
