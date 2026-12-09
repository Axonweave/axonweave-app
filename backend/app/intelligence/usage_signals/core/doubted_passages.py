"""Locates a doubted passage inside an answer and merges overlapping ranges. Pure stdlib."""

from __future__ import annotations

from collections.abc import Sequence


def locate(content: str, selected: str) -> tuple[int, int] | None:
    """Character range of `selected` inside `content`, or None when it cannot be found. When the
    browser's selection differs in whitespace, the first and last few words are matched instead."""
    if not selected.strip():
        return None
    i = content.find(selected)
    if i >= 0:
        return i, i + len(selected)
    words = selected.split()
    head, tail = " ".join(words[:3]), " ".join(words[-3:])
    start = content.find(head)
    if start < 0:
        return None
    end = content.find(tail, start)
    if end < 0:
        return None
    return start, end + len(tail)


def merge(ranges: Sequence[tuple[int, int]]) -> list[tuple[int, int]]:
    """Overlapping or touching ranges joined, sorted by start."""
    out: list[tuple[int, int]] = []
    for start, end in sorted(r for r in ranges if r[1] > r[0]):
        if out and start <= out[-1][1]:
            out[-1] = (out[-1][0], max(out[-1][1], end))
        else:
            out.append((start, end))
    return out
