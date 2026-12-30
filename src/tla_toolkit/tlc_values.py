"""Equality keys for finite values in TLC state dumps."""

from __future__ import annotations

import re
from collections.abc import Hashable


# Quoted strings are single tokens, including punctuation and escaped quotes.
_TOKEN = re.compile(
    r'\s*("(?:[^"\\]|\\.)*"|<<|>>|\|->|:>|@@|-?\d+\.\.-?\d+|\w+|-?\d+|[][(){},])'
)
_FIELD = re.compile(r"[A-Za-z_][A-Za-z_0-9]*")


class _Reader:
    def __init__(self, text: str) -> None:
        self.text = text
        self.pos = 0

    def take(self) -> str:
        match = _TOKEN.match(self.text, self.pos)
        if match is None:
            raise ValueError("expected TLC value")
        self.pos = match.end()
        return match[1]

    def expect(self, token: str) -> None:
        if self.take() != token:
            raise ValueError("unexpected TLC delimiter")

    def value(self) -> Hashable:
        token = self.take()
        if token in {"{", "<<"}:
            end = "}" if token == "{" else ">>"
            items: list[Hashable] = []
            lookahead = _TOKEN.match(self.text, self.pos)
            if lookahead is not None and lookahead[1] == end:
                self.pos = lookahead.end()
            else:
                while True:
                    items.append(self.value())
                    sep = self.take()
                    if sep == end:
                        break
                    if sep != ",":
                        raise ValueError("expected comma")
            if token == "{":
                values = frozenset(items)
                numbers = [v for v in values if isinstance(v, int)]
                if numbers and len(numbers) == len(values):
                    lo, hi = min(numbers), max(numbers)
                    if hi - lo + 1 == len(numbers):
                        return ("interval", lo, hi)
                return ("set", values)
            # A TLA+ tuple is a function with domain 1..Len(tuple).
            return ("function", frozenset(enumerate(items, 1)))
        if token in {"[", "("}:
            record = token == "["
            end, separator = ("]", ",") if record else (")", "@@")
            fields: dict[Hashable, Hashable] = {}
            key: Hashable
            while True:
                if record:
                    name = self.take()
                    if not _FIELD.fullmatch(name):
                        raise ValueError("expected record field")
                    key = f'"{name}"'
                    self.expect("|->")
                else:
                    key = self.value()
                    self.expect(":>")
                if key in fields:
                    raise ValueError("duplicate function key")
                fields[key] = self.value()
                sep = self.take()
                if sep == end:
                    break
                if sep != separator:
                    raise ValueError("unexpected function separator")
            return ("function", frozenset(fields.items()))
        if token.startswith('"'):
            return token
        if ".." in token:
            # Compare an interval with an enumerated set without expanding it.
            lo, hi = map(int, token.split(".."))
            return ("interval", lo, hi) if lo <= hi else ("set", frozenset())
        if token.lstrip("-").isdigit():
            return int(token)
        if token[0].isalnum() or token[0] == "_":
            return token
        raise ValueError("expected TLC atom")


def value_key(text: str) -> Hashable:
    """Ignore layout and field order, retaining string contents and tuple order.

    Never guess the meaning of a partial parse or a printer extension. Keep
    such values opaque so distinct spellings cannot be merged by accident.
    """
    reader = _Reader(text)
    try:
        value = reader.value()
        if not text[reader.pos:].strip():
            return value
    except (ValueError, RecursionError):
        pass
    return ("opaque", text)
