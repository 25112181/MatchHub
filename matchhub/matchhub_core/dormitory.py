"""Phân phòng ký túc xá: giới tính, sức chứa và nguyện vọng ở cùng bạn (F4)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Sequence

import numpy as np
from scipy.optimize import Bounds, LinearConstraint, milp
from scipy.sparse import csr_matrix


@dataclass
class DormResult:
    """``satisfied`` là số nguyện vọng (có hướng) được đáp ứng, ``upper`` là cận trên."""

    room_of: list[int]
    satisfied: int
    upper: int
    certified: bool
    unplaced: list[int]


def satisfied_wishes(room_of: Sequence[int], wishes: Sequence[Sequence[int]]) -> int:
    return sum(room_of[s] >= 0 and room_of[s] == room_of[t] for s, w in enumerate(wishes) for t in w)


def _simple_bound(gender: Sequence[str], room_gender: Sequence[str], capacity: Sequence[int],
                  wishes: Sequence[Sequence[int]]) -> int:
    big = {g: max((c for c, h in zip(capacity, room_gender) if h == g), default=0)
           for g in set(gender)}
    return sum(min(sum(gender[t] == gender[s] for t in w), max(big[gender[s]] - 1, 0))
               for s, w in enumerate(wishes))


def allocate(gender: Sequence[str], room_gender: Sequence[str], capacity: Sequence[int],
             wishes: Sequence[Sequence[int]], exact_limit: int = 24,
             time_limit: float = 10.0) -> DormResult:
    """Xếp được nhiều người nhất, rồi cực đại số nguyện vọng ở cùng.

    Với phòng từ 3 chỗ, bài toán chứa bài toán phân hoạch thành tam giác nên NP-khó: thuật toán
    dùng tham lam và đổi chỗ cục bộ; giới nào có không quá ``exact_limit`` người thì giải thêm
    quy hoạch nguyên để chứng nhận.
    """
    n, k = len(gender), len(capacity)
    if any(c < 0 for c in capacity):
        raise ValueError("sức chứa không được âm")
    if any(t == s or not 0 <= t < n for s, w in enumerate(wishes) for t in w):
        raise ValueError("nguyện vọng ở cùng có chỉ số không hợp lệ")
    weight: dict[tuple[int, int], int] = {}
    for s, w in enumerate(wishes):
        for t in set(w):
            if gender[s] == gender[t]:
                e = (min(s, t), max(s, t))
                weight[e] = weight.get(e, 0) + 1
    near: list[dict[int, int]] = [{} for _ in range(n)]
    for (a, b), w2 in weight.items():
        near[a][b] = near[b][a] = w2

    room_of = [-1] * n
    free = list(capacity)
    for g in sorted(set(gender)):
        people = {s for s in range(n) if gender[s] == g}
        rooms = sorted((r for r in range(k) if room_gender[r] == g), key=lambda r: -capacity[r])
        for r in rooms:  # lấp từng phòng: luôn thêm người có nhiều bạn trong phòng nhất
            group: list[int] = []
            while free[r] > 0 and people:
                s = max(people, key=lambda x: (sum(near[x].get(y, 0) for y in group),
                                               sum(near[x].values()), -x))
                people.remove(s)
                group.append(s)
                room_of[s] = r
                free[r] -= 1

    def pull(s: int, r: int, skip: int) -> int:
        return sum(w for t, w in near[s].items() if t != skip and room_of[t] == r)

    improved = True
    while improved:
        improved = False
        for s in range(n):
            for t in range(s + 1, n):
                a, b = room_of[s], room_of[t]
                if gender[s] != gender[t] or a == b or a < 0 or b < 0:
                    continue
                if pull(s, b, t) + pull(t, a, s) > pull(s, a, t) + pull(t, b, s):
                    room_of[s], room_of[t] = b, a
                    improved = True

    upper = 0
    for g in sorted(set(gender)):  # hai giới không dùng chung phòng nên là các bài toán độc lập
        people = {s for s in range(n) if gender[s] == g}
        mine = [[t for t in w if t in people] if s in people else [] for s, w in enumerate(wishes)]
        value = satisfied_wishes(room_of, mine)
        bound = _simple_bound(gender, room_gender, capacity, mine)
        if value < bound and len(people) <= exact_limit:
            ids = sorted(people)
            pos = {s: i for i, s in enumerate(ids)}
            rooms = [r for r in range(k) if room_gender[r] == g]
            exact = _milp([g] * len(ids), [g] * len(rooms), [capacity[r] for r in rooms],
                          {(pos[a], pos[b]): w2 for (a, b), w2 in weight.items() if a in people},
                          sum(room_of[s] >= 0 for s in ids), time_limit)
            if exact is not None:
                sol, limit = exact
                bound = min(bound, limit)
                cand = list(room_of)
                for s, r in zip(ids, sol):
                    cand[s] = rooms[r] if r >= 0 else -1
                if satisfied_wishes(cand, mine) > value:
                    room_of, value = cand, satisfied_wishes(cand, mine)
        upper += bound
    total = satisfied_wishes(room_of, wishes)
    return DormResult(room_of, total, upper, total == upper, [s for s in range(n) if room_of[s] < 0])


def _milp(gender: Sequence[str], room_gender: Sequence[str], capacity: Sequence[int],
          weight: dict[tuple[int, int], int], placed: int,
          time_limit: float) -> tuple[list[int], int] | None:
    n, k = len(gender), len(capacity)
    x = {(s, r): i for i, (s, r) in enumerate((s, r) for s in range(n) for r in range(k)
                                              if gender[s] == room_gender[r])}
    y: dict[tuple[int, int, int], int] = {}
    for a, b in weight:
        for r in range(k):
            if (a, r) in x:
                y[a, b, r] = len(x) + len(y)
    if not y:
        return None
    size = len(x) + len(y)
    rows: list[int] = []
    cols: list[int] = []
    vals: list[float] = []
    lo: list[float] = []
    hi: list[float] = []

    def add(terms: list[tuple[int, float]], low: float, high: float) -> None:
        for j, c in terms:
            rows.append(len(lo))
            cols.append(j)
            vals.append(c)
        lo.append(low)
        hi.append(high)

    for s in range(n):
        add([(x[s, r], 1.0) for r in range(k) if (s, r) in x], 0, 1)
    for r in range(k):
        add([(x[s, r], 1.0) for s in range(n) if (s, r) in x], 0, capacity[r])
    add([(i, 1.0) for i in x.values()], placed, placed)
    for (a, b, r), j in y.items():
        add([(j, 1.0), (x[a, r], -1.0)], -np.inf, 0)
        add([(j, 1.0), (x[b, r], -1.0)], -np.inf, 0)
    cost = np.zeros(size)
    for (a, b, _), j in y.items():
        cost[j] = -weight[a, b]
    res = milp(cost, constraints=LinearConstraint(csr_matrix((vals, (rows, cols)),
                                                             shape=(len(lo), size)), lo, hi),
               integrality=np.ones(size), bounds=Bounds(0, 1), options={"time_limit": time_limit})
    if res.x is None:
        return None
    room_of = [-1] * n
    for (s, r), i in x.items():
        if res.x[i] > 0.5:
            room_of[s] = r
    return room_of, int(np.floor(-res.mip_dual_bound + 1e-6))
