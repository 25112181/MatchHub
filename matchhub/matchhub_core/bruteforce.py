"""Lời giải vét cạn cho dữ liệu nhỏ, chỉ dùng để đối chứng (R3, N3)."""

from __future__ import annotations

from typing import Iterator, Sequence

from .instance import Instance
from .roommates import Prefs, rank_matrix, roommate_blocking_pairs
from .instance import UNACCEPTABLE
from .verify import blocking_pairs


def all_matchings(inst: Instance) -> Iterator[list[int]]:
    adj = inst.edges()
    left = list(inst.quota)
    cur = [-1] * inst.n

    def rec(s: int) -> Iterator[list[int]]:
        if s == inst.n:
            yield list(cur)
            return
        yield from rec(s + 1)
        for p in adj[s]:
            if left[p] > 0:
                left[p] -= 1
                cur[s] = p
                yield from rec(s + 1)
                cur[s] = -1
                left[p] += 1

    yield from rec(0)


def stable_matchings(inst: Instance) -> list[list[int]]:
    return [a for a in all_matchings(inst) if not blocking_pairs(inst, a)]


def roommate_matchings(prefs: Prefs) -> Iterator[list[int]]:
    rank = rank_matrix(prefs)
    n = len(prefs)
    cur = [-1] * n

    def rec(x: int, taken: int) -> Iterator[list[int]]:
        if x == n:
            yield list(cur)
            return
        if taken >> x & 1:
            yield from rec(x + 1, taken)
            return
        yield from rec(x + 1, taken)
        for y in range(x + 1, n):
            if not taken >> y & 1 and rank[x, y] != UNACCEPTABLE:
                cur[x], cur[y] = y, x
                yield from rec(x + 1, taken | 1 << y)
                cur[x] = cur[y] = -1

    yield from rec(0, 0)


def stable_roommates(prefs: Prefs) -> list[list[int]]:
    """Mọi nghiệm ổn định; duyệt quay lui, cắt nhánh ngay khi hai người đã xếp xong chặn nhau."""
    rank = rank_matrix(prefs).tolist()
    n = len(prefs)
    cur = [-1] * n
    out: list[list[int]] = []

    def level(x: int) -> int:
        return UNACCEPTABLE if cur[x] < 0 else int(rank[x][cur[x]])

    def ok(x: int, fixed: Sequence[int]) -> bool:
        lx = level(x)
        return not any(rank[x][z] < lx and rank[z][x] < level(z) for z in fixed)

    def rec(left: list[int], fixed: list[int]) -> None:
        if not left:
            out.append(list(cur))
            return
        x, rest = left[0], left[1:]
        if ok(x, fixed):
            rec(rest, fixed + [x])
        for y in rest:
            if rank[x][y] != UNACCEPTABLE:
                cur[x], cur[y] = y, x
                if ok(x, fixed) and ok(y, fixed):
                    rec([z for z in rest if z != y], fixed + [x, y])
                cur[x] = cur[y] = -1

    rec(list(range(n)), [])
    return out


def min_roommate_blocking(prefs: Prefs) -> int:
    """Số cặp chặn nhỏ nhất trong các ghép cặp có nhiều người được ghép nhất."""
    best: dict[int, int] = {}
    for a in roommate_matchings(prefs):
        k = a.count(-1)
        if k <= min(best, default=k):
            v = len(roommate_blocking_pairs(prefs, a))
            best[k] = min(best.get(k, v), v)
    return best[min(best)]
