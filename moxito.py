#!/usr/bin/env python3
"""MoxitoCode 0.1.0 — tiny interpreter for .mox files."""
from __future__ import annotations
import ast
import operator as op
import sys
from pathlib import Path

VERSION = "0.1.0"
BIN_OPS = {ast.Add: op.add, ast.Sub: op.sub, ast.Mult: op.mul, ast.Div: op.truediv,
           ast.FloorDiv: op.floordiv, ast.Mod: op.mod}
CMP_OPS = {ast.Eq: op.eq, ast.NotEq: op.ne, ast.Lt: op.lt, ast.LtE: op.le,
           ast.Gt: op.gt, ast.GtE: op.ge}
UNARY_OPS = {ast.UAdd: op.pos, ast.USub: op.neg, ast.Not: op.not_}


class MoxitoError(Exception):
    pass


def evaluate(source: str, env: dict):
    source = source.replace("истина", "True").replace("ложь", "False")
    source = source.replace(" и ", " and ").replace(" или ", " or ").replace("не ", "not ")
    try:
        tree = ast.parse(source, mode="eval")
    except SyntaxError as exc:
        raise MoxitoError(f"Некорректное выражение: {source}") from exc

    def visit(node):
        if isinstance(node, ast.Constant) and isinstance(node.value, (str, int, float, bool, type(None))):
            return node.value
        if isinstance(node, ast.Name):
            if node.id in env:
                return env[node.id]
            raise MoxitoError(f"Переменная не найдена: {node.id}")
        if isinstance(node, ast.BinOp) and type(node.op) in BIN_OPS:
            return BIN_OPS[type(node.op)](visit(node.left), visit(node.right))
        if isinstance(node, ast.UnaryOp) and type(node.op) in UNARY_OPS:
            return UNARY_OPS[type(node.op)](visit(node.operand))
        if isinstance(node, ast.BoolOp):
            values = [visit(v) for v in node.values]
            return all(values) if isinstance(node.op, ast.And) else any(values)
        if isinstance(node, ast.Compare):
            left = visit(node.left)
            for operator, comparator in zip(node.ops, node.comparators):
                right = visit(comparator)
                fn = CMP_OPS.get(type(operator))
                if fn is None or not fn(left, right):
                    return False
                left = right
            return True
        if isinstance(node, (ast.List, ast.Tuple)):
            values = [visit(v) for v in node.elts]
            return values if isinstance(node, ast.List) else tuple(values)
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "длина" and len(node.args) == 1:
            return len(visit(node.args[0]))
        raise MoxitoError("Эта операция пока не поддерживается")

    return visit(tree.body)


def tokenize_lines(source: str):
    result = []
    for number, raw in enumerate(source.splitlines(), 1):
        if not raw.strip() or raw.lstrip().startswith("#"):
            continue
        indent = len(raw) - len(raw.lstrip(" "))
        if "\t" in raw[:len(raw) - len(raw.lstrip())]:
            raise MoxitoError(f"Строка {number}: используй пробелы, а не табуляцию")
        result.append((indent, raw.strip(), number))
    return result


class Interpreter:
    def __init__(self):
        self.env = {}

    def run(self, source: str):
        self.lines = tokenize_lines(source)
        self.index = 0
        self.execute_block(0)

    def execute_block(self, indent: int):
        while self.index < len(self.lines):
            level, line, number = self.lines[self.index]
            if level < indent:
                return
            if level > indent:
                raise MoxitoError(f"Строка {number}: неожиданный отступ")
            self.index += 1

            if line.startswith("иначе"):
                self.index -= 1
                return

            if line.startswith("если ") and line.endswith(":"):
                condition = bool(evaluate(line[4:-1].strip(), self.env))
                body_indent = self.next_indent(indent, number)
                if condition:
                    self.execute_block(body_indent)
                    if self.index < len(self.lines) and self.lines[self.index][1] == "иначе:" and self.lines[self.index][0] == indent:
                        self.index += 1
                        else_indent = self.next_indent(indent, number)
                        self.skip_block(else_indent)
                else:
                    self.skip_block(body_indent)
                    if self.index < len(self.lines) and self.lines[self.index][1] == "иначе:" and self.lines[self.index][0] == indent:
                        self.index += 1
                        self.execute_block(self.next_indent(indent, number))
                continue

            if line.startswith("пока ") and line.endswith(":"):
                condition_text = line[5:-1].strip()
                body_indent = self.next_indent(indent, number)
                body_start = self.index
                loops = 0
                while evaluate(condition_text, self.env):
                    loops += 1
                    if loops > 100000:
                        raise MoxitoError(f"Строка {number}: превышен лимит итераций цикла")
                    self.index = body_start
                    self.execute_block(body_indent)
                self.index = body_start
                self.skip_block(body_indent)
                continue

            if line.endswith(":"):
                raise MoxitoError(f"Строка {number}: неизвестная конструкция: {line}")

            if line.startswith("печатать(") and line.endswith(")"):
                print(evaluate(line[9:-1], self.env))
            elif line.startswith("печатать "):
                print(evaluate(line[9:].strip(), self.env))
            else:
                statement = line[5:].strip() if line.startswith("пусть ") else line
                if "=" not in statement:
                    raise MoxitoError(f"Строка {number}: неизвестная команда: {line}")
                name, expression = statement.split("=", 1)
                name = name.strip()
                if not name.isidentifier() or name in {"истина", "ложь"}:
                    raise MoxitoError(f"Строка {number}: неверное имя переменной")
                self.env[name] = evaluate(expression.strip(), self.env)

    def next_indent(self, parent, number):
        if self.index >= len(self.lines) or self.lines[self.index][0] <= parent:
            raise MoxitoError(f"Строка {number}: после двоеточия нужен блок с отступом")
        return self.lines[self.index][0]

    def skip_block(self, indent):
        while self.index < len(self.lines) and self.lines[self.index][0] >= indent:
            self.index += 1


def main():
    if len(sys.argv) == 2 and sys.argv[1] in {"--version", "-v"}:
        print(f"MoxitoCode {VERSION}")
        return 0
    if len(sys.argv) != 2:
        print("Использование: python moxito.py <файл.mox>")
        return 2
    path = Path(sys.argv[1])
    if not path.is_file():
        print(f"Файл не найден: {path}", file=sys.stderr)
        return 2
    try:
        Interpreter().run(path.read_text(encoding="utf-8"))
    except (MoxitoError, ZeroDivisionError, TypeError, ValueError) as exc:
        print(f"MoxitoCode: ошибка: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
