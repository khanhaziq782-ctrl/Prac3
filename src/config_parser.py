"""Parser and evaluator for the educational configuration language, variant 23."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from lark import Lark, Tree, Token
from lark.exceptions import LarkError

GRAMMAR = r"""
start: item*
?item: const_decl | value

const_decl: "def" NAME "=" value ";"
?value: NUMBER             -> number
      | STRING             -> string
      | dictionary
      | reference

reference: "|" NAME "|"
dictionary: "{" [pair (("," | ";")? pair)* ("," | ";")?] "}"
pair: NAME "=" value

NAME: /[a-zA-Z][_a-zA-Z0-9]*/
NUMBER: /[+-]?\d+\.?\d*[eE][+-]?\d+/
STRING: /q\([^()\n]*\)/

MULTILINE_COMMENT: /--\[\[[\s\S]*?\]\]/
%ignore MULTILINE_COMMENT
%ignore /%[^\n]*/
%ignore /[ \t\f\r\n]+/
"""

_PARSER = Lark(GRAMMAR, parser="lalr", start="start")


class ConfigError(ValueError):
    """Raised when source text is invalid or cannot be evaluated."""


def _evaluate(node: Tree | Token, constants: dict[str, Any]) -> Any:
    """Convert one syntax-tree node into a Python value."""
    if isinstance(node, Token):
        return str(node)
    if node.data == "number":
        return float(str(node.children[0]))
    if node.data == "string":
        raw = str(node.children[0])
        return raw[2:-1]
    if node.data == "reference":
        name = str(node.children[0])
        if name not in constants:
            raise ConfigError(f"Undefined constant: '{name}'")
        return constants[name]
    if node.data == "dictionary":
        result = {}
        for pair in node.children:
            if pair is None:
                continue
            key = str(pair.children[0])
            if key in result:
                raise ConfigError(f"Duplicate dictionary key: '{key}'")
            result[key] = _evaluate(pair.children[1], constants)
        return result
    if node.data == "pair":
        return str(node.children[0]), _evaluate(node.children[1], constants)
    raise ConfigError(f"Unsupported syntax element: {node.data}")


def parse_config(source: str) -> Any:
    """Parse source text, evaluate constants and return its single root value."""
    try:
        syntax = _PARSER.parse(source)
    except LarkError as exc:
        raise ConfigError(f"Syntax error: {exc}") from exc

    constants: dict[str, Any] = {}
    root_values = []

    for item in syntax.children:
        if isinstance(item, Tree) and item.data == "const_decl":
            name = str(item.children[0])
            if name in constants:
                raise ConfigError(f"Constant '{name}' is already defined")
            constants[name] = _evaluate(item.children[1], constants)
        else:
            root_values.append(_evaluate(item, constants))

    if len(root_values) != 1:
        raise ConfigError(
            "The input must contain exactly one root value " "(normally a dictionary)"
        )
    return root_values[0]


def convert_file(input_path: str, output_path: str) -> None:
    """Convert an input configuration file into a formatted JSON file."""
    source = Path(input_path).read_text(encoding="utf-8")
    result = parse_config(source)
    Path(output_path).write_text(
        json.dumps(result, ensure_ascii=False, indent=4) + "\n",
        encoding="utf-8",
    )


def main() -> int:
    """Run the command-line interface."""
    import argparse
    import sys

    parser = argparse.ArgumentParser(
        description="Convert Variant 23 configuration language to JSON."
    )
    parser.add_argument("input", help="path to the source configuration file")
    parser.add_argument("output", help="path to the resulting JSON file")
    args = parser.parse_args()

    try:
        convert_file(args.input, args.output)
    except (OSError, ConfigError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
