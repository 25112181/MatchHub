"""Thuật toán ghép cặp có thứ hạng đồng hạng phía doanh nghiệp."""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass
from typing import Sequence

from .instance import Instance


@dataclass
class KiralyResult:
    matching: list[int]
    matched: int
    stable: bool
    blocking_pairs: list[tuple[int, int]]


def employer_rank_matrix(
    prefs: Sequence[Sequence[Sequence[int]]],
    n: int,
) -> list[list[int]]:
    m = len(prefs)
    rank = [[10**9] * n for _ in range(m)]

    for p, groups in enumerate(prefs):
        for level, group in enumerate(groups):
            for s in group:
                if not 0 <= s < n:
                    raise ValueError(f"Sinh viên {s} không hợp lệ.")
                if rank[p][s] != 10**9:
                    raise ValueError(f"Sinh viên {s} bị xếp lặp ở vị trí {p}.")
                rank[p][s] = level

    return rank


def blocking_pairs_with_ties(
    inst: Instance,
    employer_rank: list[list[int]],
    matching: list[int],
) -> list[tuple[int, int]]:
    assigned: list[list[int]] = [[] for _ in range(inst.m)]

    for s, p in enumerate(matching):
        if p >= 0:
            assigned[p].append(s)

    blocked = []

    for s in range(inst.n):
        current = matching[s]
        current_rank = (
            inst.student_rank[s, current]
            if current >= 0
            else float("inf")
        )

        for p in range(inst.m):
            if not inst.acceptable(s, p):
                continue

            if inst.student_rank[s, p] >= current_rank:
                continue

            if inst.quota[p] == 0:
                continue

            if len(assigned[p]) < inst.quota[p]:
                blocked.append((s, p))
                continue

            worst_rank = max(
                employer_rank[p][x] for x in assigned[p]
            )

            if employer_rank[p][s] < worst_rank:
                blocked.append((s, p))

    return blocked


def kiraly(
    inst: Instance,
    employer_rank: list[list[int]],
) -> KiralyResult:

    if len(employer_rank) != inst.m:
        raise ValueError("Số hàng employer_rank không khớp số vị trí.")

    if any(len(row) != inst.n for row in employer_rank):
        raise ValueError("Kích thước employer_rank không hợp lệ.")

    prefs = inst.edges()
    phase = [0] * inst.n
    nxt = [0] * inst.n

    assigned = [-1] * inst.n
    held: list[list[int]] = [[] for _ in range(inst.m)]

    queue = deque(range(inst.n))

    def employer_key(p: int, s: int) -> tuple[int, int, int]:
        return (employer_rank[p][s], -phase[s], s)

    while queue:
        s = queue.popleft()

        while assigned[s] == -1:
            if nxt[s] >= len(prefs[s]):
                if phase[s] == 0:
                    phase[s] = 1
                    nxt[s] = 0
                    continue
                break

            p = prefs[s][nxt[s]]
            nxt[s] += 1

            if inst.quota[p] == 0:
                continue

            if len(held[p]) < inst.quota[p]:
                held[p].append(s)
                assigned[s] = p
                break

            worst = max(
                held[p],
                key=lambda x: employer_key(p, x),
            )

            if employer_key(p, s) < employer_key(p, worst):
                held[p].remove(worst)
                held[p].append(s)

                assigned[worst] = -1
                assigned[s] = p

                queue.append(worst)
                break

    blocked = blocking_pairs_with_ties(
        inst,
        employer_rank,
        assigned,
    )

    return KiralyResult(
        matching=assigned,
        matched=sum(p >= 0 for p in assigned),
        stable=len(blocked) == 0,
        blocking_pairs=blocked,
    )