"""Phép quay, liệt kê mọi ghép cặp ổn định và ghép cặp ổn định công bằng (T6).

Áp dụng cho bài toán một–một, danh sách có thể không đầy đủ.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Iterator

from .gale_shapley import student_optimal
from .instance import UNACCEPTABLE, Instance
from .maxflow import max_weight_closure

Rotation = list[tuple[int, int]]


@dataclass
class RotationPoset:
    """``needs[r]``: các phép quay phải khử trước ``r``; phép quay đánh số theo thứ tự khử được."""

    start: list[int]
    rotations: list[Rotation]
    needs: list[set[int]]

    def apply(self, chosen: set[int]) -> list[int]:
        """Ghép cặp ứng với một tập phép quay đóng."""
        out = list(self.start)
        for r in sorted(chosen):
            rot = self.rotations[r]
            for i, (s, _) in enumerate(rot):
                out[s] = rot[(i + 1) % len(rot)][1]
        return out


def rotation_poset(inst: Instance) -> RotationPoset:
    """Tìm mọi phép quay và quan hệ trước–sau trong ``O(n²)``."""
    if any(q != 1 for q in inst.quota):
        raise ValueError("phép quay chỉ định nghĩa cho bài toán một–một (mọi chỉ tiêu bằng 1)")
    start = student_optimal(inst).assigned
    partner = list(start)
    holder = [-1] * inst.m
    for s, p in enumerate(partner):
        if p >= 0:
            holder[p] = s
    prefs = inst.student_prefs
    srank, prank = inst.student_rank, inst.position_rank
    ptr = [int(srank[s, p]) + 1 if p >= 0 else 0 for s, p in enumerate(partner)]
    dead = [p < 0 for p in partner]
    label: dict[tuple[int, int], int] = {}  # cặp bị loại -> phép quay đã loại nó
    moved: list[int] = [-1] * inst.n  # phép quay gần nhất có s tham gia
    rotations: list[Rotation] = []
    needs: list[set[int]] = []

    def successor(s: int) -> int:
        """Vị trí đầu tiên sau chỗ hiện tại của ``s`` thích ``s`` hơn người đang giữ."""
        while ptr[s] < len(prefs[s]):
            p = int(prefs[s][ptr[s]])
            r = prank[p, s]
            if r != UNACCEPTABLE:
                if holder[p] < 0:
                    return -1  # p luôn trống: s không thể xuống dưới p mà vẫn ổn định
                if r < prank[p, holder[p]]:
                    return p
            ptr[s] += 1
        return -1

    stack: list[int] = []
    where: dict[int, int] = {}
    seed = 0
    while True:
        if not stack:
            while seed < inst.n and dead[seed]:
                seed += 1
            if seed == inst.n:
                break
            stack.append(seed)
            where[seed] = 0
        p = successor(stack[-1])
        if p < 0 or dead[holder[p]]:
            s = stack.pop()
            del where[s]
            dead[s] = True
            continue
        t = holder[p]
        if t not in where:
            where[t] = len(stack)
            stack.append(t)
            continue
        cyc = stack[where[t]:]
        del stack[where[t]:]
        for s in cyc:
            del where[s]
        rid = len(rotations)
        rot = [(s, partner[s]) for s in cyc]
        before: set[int] = set()
        for i, (s, p_old) in enumerate(rot):
            p_new = rot[(i + 1) % len(rot)][1]
            if moved[s] >= 0:
                before.add(moved[s])
            for j in range(int(srank[s, p_old]) + 1, int(srank[s, p_new])):
                r = label.get((s, int(prefs[s][j])))
                if r is not None:
                    before.add(r)
            moved[s] = rid
        for i, (s, _) in enumerate(rot):
            t, p_new = rot[(i + 1) % len(rot)]
            for x in inst.position_prefs[p_new][int(prank[p_new, s]) + 1: int(prank[p_new, t]) + 1]:
                label[(int(x), p_new)] = rid
            partner[s] = p_new
            holder[p_new] = s
            ptr[s] += 1
        rotations.append(rot)
        needs.append(before)
    return RotationPoset(start, rotations, needs)


def all_stable_matchings(inst: Instance, limit: int | None = None) -> Iterator[list[int]]:
    """Liệt kê mọi ghép cặp ổn định, mỗi cái đúng một lần (mỗi tập đóng cho một ghép cặp)."""
    poset = rotation_poset(inst)
    k = len(poset.rotations)
    produced = 0
    stack: list[tuple[int, frozenset[int]]] = [(0, frozenset())]
    while stack:
        r, chosen = stack.pop()
        if r == k:
            yield poset.apply(set(chosen))
            produced += 1
            if limit is not None and produced >= limit:
                return
            continue
        if poset.needs[r] <= chosen:
            stack.append((r + 1, chosen | {r}))
        stack.append((r + 1, chosen))


def rank_cost(inst: Instance, assigned: list[int]) -> int:
    """Tổng thứ hạng (từ 1) của cả hai phía."""
    return sum(int(inst.student_rank[s, p]) + int(inst.position_rank[p, s]) + 2
               for s, p in enumerate(assigned) if p >= 0)


def egalitarian(inst: Instance, cost: Callable[[int, int], int] | None = None) -> list[int]:
    """Ghép cặp ổn định cực tiểu ``Σ cost(s, p)``, quy về bao đóng trọng số cực đại.

    Mặc định ``cost`` là tổng thứ hạng của hai phía (ghép cặp công bằng).
    """
    sr, pr = inst.student_rank, inst.position_rank
    value = cost or (lambda s, p: int(sr[s, p]) + int(pr[p, s]))
    poset = rotation_poset(inst)
    weight = [sum(value(s, p) - value(s, rot[(i + 1) % len(rot)][1])
                  for i, (s, p) in enumerate(rot)) for rot in poset.rotations]
    return poset.apply(max_weight_closure(weight, poset.needs))


def split_quota(inst: Instance) -> tuple[Instance, list[int]]:
    """Tách vị trí chỉ tiêu ``q`` thành ``q`` chỗ; mọi sinh viên xếp các chỗ theo cùng thứ tự.

    Ghép cặp ổn định của hai bài toán tương ứng một–một. Trả về bài toán mới và vị trí của từng chỗ.
    """
    seat_of = [p for p in range(inst.m) for _ in range(min(inst.quota[p], inst.n))]
    seats: list[list[int]] = [[] for _ in range(inst.m)]
    for j, p in enumerate(seat_of):
        seats[p].append(j)
    return Instance([[j for p in lst for j in seats[p]] for lst in inst.student_prefs],
                    [inst.position_prefs[p] for p in seat_of]), seat_of


def egalitarian_quota(inst: Instance) -> list[int]:
    """Ghép cặp ổn định công bằng cho bài toán có chỉ tiêu; thứ hạng tính trên danh sách gốc."""
    one, seat_of = split_quota(inst)
    sr, pr = inst.student_rank, inst.position_rank
    best = egalitarian(one, lambda s, j: int(sr[s, seat_of[j]]) + int(pr[seat_of[j], s]))
    return [seat_of[j] if j >= 0 else -1 for j in best]
