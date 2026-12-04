"""Command-line translator for configuration language variant 9."""

import argparse
import json
import sys
from pathlib import Path

from lark import Lark, Transformer, UnexpectedInput, v_args


GRAMMAR = r"""
    start: declaration*
    declaration: NAME "<-" value ";"
    ?value: NUMBER                  -> number
          | array
          | reference
    array: "#(" value* ")"
    reference: "![" NAME "]"       -> reference
    NUMBER: /\d*\.\d+/
    NAME: /[_A-Z][_a-zA-Z0-9]*/
    %import common.WS
    %ignore WS
"""

PARSER = Lark(GRAMMAR, parser="lalr")


class EvaluationError(ValueError):
    """Raised when a constant cannot be evaluated."""


@v_args(inline=True)
class BuildTree(Transformer):
    """Convert the parsed syntax tree into Python values."""

    def number(self, token):
        return float(token)

    def array(self, *values):
        return list(values)

    def reference(self, name):
        return ("__reference__", str(name))

    def declaration(self, name, value):
        return (str(name), value)

    def start(self, *declarations):
        return list(declarations)


def resolve(value, constants, stack=()):
    """Resolve references recursively, including references inside arrays."""
    if isinstance(value, tuple) and len(value) == 2:
        marker, name = value
        if marker == "__reference__":
            if name not in constants:
                raise EvaluationError(f"Неизвестная константа: {name}")
            if name in stack:
                chain = " -> ".join((*stack, name))
                raise EvaluationError(f"Циклическая зависимость: {chain}")
            return resolve(constants[name], constants, (*stack, name))
    if isinstance(value, list):
        return [resolve(item, constants, stack) for item in value]
    return value


def translate(source):
    """Parse source text and return a dictionary of evaluated constants."""
    try:
        tree = BuildTree().transform(PARSER.parse(source))
    except UnexpectedInput as exc:
        context = exc.get_context(source, span=35)
        raise EvaluationError(
            f"Синтаксическая ошибка, строка {exc.line}, "
            f"столбец {exc.column}:\n{context}"
        ) from exc

    raw = {}
    for name, value in tree:
        if name in raw:
            raise EvaluationError(f"Константа объявлена повторно: {name}")
        raw[name] = value

    return {name: resolve(value, raw, (name,)) for name, value in raw.items()}


def main():
    """Read DSL from stdin and write JSON to the requested file."""
    parser = argparse.ArgumentParser(
        description="Транслятор учебного конфигурационного языка, вариант 9"
    )
    parser.add_argument("output", help="путь к выходному JSON-файлу")
    args = parser.parse_args()

    source = sys.stdin.read()
    try:
        result = translate(source)
        Path(args.output).write_text(
            json.dumps(result, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
    except (EvaluationError, OSError) as exc:
        print(f"Ошибка: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
