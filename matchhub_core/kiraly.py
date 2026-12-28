"""Thuật toán ghép cặp có thứ hạng đồng hạng phía doanh nghiệp."""

from __future__ import annotations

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
    """Tạo ma trận thứ hạng; các sinh viên trong cùng nhóm có thứ hạng bằng nhau."""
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
    """Tìm cặp chặn khi cả hai bên đều thích nhau hơn hẳn."""
    assigned = [[] for _ in range(inst.m)]

    for s, p in enumerate(matching):
        if p >= 0:
            assigned[p].append(s)

    blocked = []

    for s in range(inst.n):
        current = matching[s]
        current_student_rank = (
            inst.student_rank[s, current] if current >= 0 else float("inf")
        )

        for p in range(inst.m):
            if not inst.acceptable(s, p):
                continue

            if inst.student_rank[s, p] >= current_student_rank:
                continue

            if len(assigned[p]) < inst.quota[p]:
                blocked.append((s, p))
                continue

            worst_rank = max(employer_rank[p][x] for x in assigned[p])

            if employer_rank[p][s] < worst_rank:
                blocked.append((s, p))

    return blocked