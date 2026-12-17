"""The Rectangle class from the assignment's second part.

Spec: a class that takes length: int and width: int, is iterable, and yields
{'length': value} first and {'width': value} second.
"""

from __future__ import annotations

from typing import Iterator


def _positive_int(name: str, value: object) -> int:
    """Validate one side of the rectangle.

    bool is rejected even though it subclasses int: Rectangle(True, True) is a
    typo, not a 1x1 rectangle.
    """
    if isinstance(value, bool) or not isinstance(value, int):
        raise TypeError(f"{name} must be an int, got {type(value).__name__}")
    if value <= 0:
        raise ValueError(f"{name} must be greater than 0, got {value}")
    return value


class Rectangle:
    """A rectangle of integer size that iterates as length, then width."""

    __slots__ = ("_length", "_width")

    def __init__(self, length: int, width: int) -> None:
        self._length = _positive_int("length", length)
        self._width = _positive_int("width", width)

    @property
    def length(self) -> int:
        return self._length

    @property
    def width(self) -> int:
        return self._width

    def __iter__(self) -> Iterator[dict[str, int]]:
        yield {"length": self._length}
        yield {"width": self._width}

    def __repr__(self) -> str:
        return f"Rectangle(length={self._length}, width={self._width})"

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Rectangle):
            return NotImplemented
        return (self._length, self._width) == (other._length, other._width)

    def __hash__(self) -> int:
        return hash((self._length, self._width))
