"""Bạn cùng phòng ổn định: Irving (T7), phân hoạch ổn định của Tan làm chứng nhận (F5)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Sequence

import numpy as np

from .instance import UNACCEPTABLE, InvalidInstance, IntArray

Prefs = Sequence[Sequence[int]]


def rank_matrix(prefs: Prefs) -> IntArray:
    """Thứ hạng ``rank[x, y]``; cặp chỉ hợp lệ khi hai người cùng liệt kê nhau."""
    n = len(prefs)
    errors = []
    rank = np.full((n, n), UNACCEPTABLE, dtype=np.int32)
    for x, lst in enumerate(prefs):
        if len(set(lst)) != len(lst):
            errors.append(f"danh sách của người {x} có phần tử lặp")
        elif any(not 0 <= y < n or y == x for y in lst):
            errors.append(f"danh sách của người {x} chứa chính mình hoặc chỉ số ngoài phạm vi")
        else:
            rank[x, list(lst)] = np.arange(len(lst), dtype=np.int32)
    if errors:
        raise InvalidInstance(errors)
    rank[rank.T == UNACCEPTABLE] = UNACCEPTABLE
    return rank


def roommate_blocking_pairs(prefs: Prefs, partner: Sequence[int]) -> list[tuple[int, int]]:
    rank = rank_matrix(prefs)
    cur = [int(rank[x, p]) if p >= 0 else UNACCEPTABLE for x, p in enumerate(partner)]
    return [(x, y) for x in range(len(prefs)) for y in range(x + 1, len(prefs))
            if rank[x, y] < cur[x] and rank[y, x] < cur[y]]


class _Table:
    """Bảng ưu tiên rút gọn: xóa cặp đối xứng, con trỏ đầu/nhì/cuối chỉ đi một chiều."""

    def __init__(self, prefs: Prefs, rank: IntArray):
        self.prefs = prefs
        self.rank = rank
        self.alive = rank != UNACCEPTABLE
        self.size = [int(c) for c in self.alive.sum(axis=1)]
        self.lo = [0] * len(prefs)
        self.mid = [1] * len(prefs)
        self.hi = [len(x) - 1 for x in prefs]

    def first(self, x: int) -> int:
        while not self.alive[x, self.prefs[x][self.lo[x]]]:
            self.lo[x] += 1
        return self.prefs[x][self.lo[x]]

    def second(self, x: int) -> int:
        self.first(x)
        self.mid[x] = max(self.mid[x], self.lo[x] + 1)
        while not self.alive[x, self.prefs[x][self.mid[x]]]:
            self.mid[x] += 1
        return self.prefs[x][self.mid[x]]

    def last(self, x: int) -> int:
        while not self.alive[x, self.prefs[x][self.hi[x]]]:
            self.hi[x] -= 1
        return self.prefs[x][self.hi[x]]

    def delete(self, x: int, y: int) -> None:
        self.alive[x, y] = self.alive[y, x] = False
        self.size[x] -= 1
        self.size[y] -= 1

    def truncate_after(self, x: int, y: int) -> list[int]:
        """Xóa khỏi danh sách của ``x`` mọi người đứng sau ``y``."""
        gone = []
        while (z := self.last(x)) != y:
            self.delete(x, z)
            gone.append(z)
        return gone


def irving(prefs: Prefs) -> list[int] | None:
    """Ghép cặp ổn định, hoặc ``None`` nếu không tồn tại. ``O(n²)``.

    Người có danh sách rỗng sau pha 1 không được ghép trong mọi nghiệm ổn định (giá trị ``-1``).
    """
    n = len(prefs)
    table = _Table(prefs, rank_matrix(prefs))
    # Pha 1: lần lượt đề nghị; y nhận đề nghị của x thì loại mọi người kém x.
    holds = [-1] * n
    queue = list(range(n - 1, -1, -1))
    while queue:
        x = queue.pop()
        if table.size[x] == 0:
            continue
        y = table.first(x)
        holds[y] = x
        for z in table.truncate_after(y, x):
            if holds[z] >= 0 and holds[z] == y:
                holds[z] = -1
            queue.append(z)
    # Sau pha 1 bảng thỏa: y đứng đầu danh sách x khi và chỉ khi x đứng cuối danh sách y.
    # Pha 2: khử phép quay cho tới khi mỗi danh sách còn tối đa một người.
    stack: list[int] = []
    where: dict[int, int] = {}
    seed = 0
    while True:
        while stack and table.size[stack[-1]] < 2:
            del where[stack.pop()]
        if not stack:
            while seed < n and table.size[seed] < 2:
                seed += 1
            if seed == n:
                break
            stack.append(seed)
            where[seed] = 0
        nxt = table.last(table.second(stack[-1]))
        if nxt not in where:
            where[nxt] = len(stack)
            stack.append(nxt)
            continue
        cyc = stack[where[nxt]:]
        del stack[where[nxt]:]
        for x in cyc:
            del where[x]
        for x, y in [(x, table.second(x)) for x in cyc]:
            if not table.alive[y, x]:
                return None
            for z in table.truncate_after(y, x):
                if table.size[z] == 0:
                    return None
    return [table.first(x) if table.size[x] else -1 for x in range(n)]


@dataclass
class StablePartition:
    """Hoán vị ``succ`` của Tan (1991); ``odd`` là các chu trình lẻ độ dài từ 3 trở lên."""

    succ: list[int]
    odd: list[list[int]]
    single: list[int]


def partition_errors(prefs: Prefs, succ: Sequence[int]) -> list[str]:
    """Kiểm tra hai điều kiện của phân hoạch ổn định; rỗng nghĩa là chứng nhận hợp lệ."""
    rank = rank_matrix(prefs)
    n = len(prefs)
    pred = [-1] * n
    for x, y in enumerate(succ):
        pred[y] = x
    if -1 in pred:
        return ["succ không phải là hoán vị"]

    def r(x: int, y: int) -> int:
        return UNACCEPTABLE if x == y else int(rank[x, y])

    errors = []
    for x in range(n):
        if succ[x] != x and r(x, succ[x]) == UNACCEPTABLE:
            errors.append(f"{x} và {succ[x]} không chấp nhận nhau")
        if succ[x] != pred[x] and r(x, succ[x]) >= r(x, pred[x]):
            errors.append(f"{x} không thích người sau hơn người trước")
        for y in range(x + 1, n):
            if r(x, y) < r(x, pred[x]) and r(y, x) < r(y, pred[y]):
                errors.append(f"cặp ({x}, {y}) phá phân hoạch")
    return errors


def stable_partition(prefs: Prefs) -> StablePartition:
    """Phân hoạch ổn định, thêm dần từng người (Tan và Hsueh, 1995).

    Người mới đề nghị người tốt nhất chịu nhận mình. Đụng một cặp thì người bị bỏ đề nghị tiếp;
    đụng một chu trình lẻ thì chu trình tách thành các cặp; nếu dãy đề nghị lặp lại thì những
    người trong dãy tạo thành một chu trình lẻ mới.
    """
    rank = rank_matrix(prefs)
    n = len(prefs)
    succ = list(range(n))
    pred = list(range(n))

    def r(x: int, y: int) -> int:
        return UNACCEPTABLE if x == y else int(rank[x, y])

    def pair(x: int, y: int) -> None:
        succ[x] = pred[x] = y
        succ[y] = pred[y] = x

    for k in range(n):
        x = k
        events: list[tuple[int, int]] = []
        seen: dict[tuple[int, int], int] = {}
        while True:
            y = next((z for z in prefs[x] if z <= k and rank[x, z] != UNACCEPTABLE
                      and r(z, x) < r(z, pred[z])), -1)
            if y < 0:
                succ[x] = pred[x] = x
                break
            if (x, y) in seen:
                loop = events[seen[(x, y)]:]
                givers = {a for a, _ in loop}
                # đúng một vòng: mỗi người đề nghị một lần và nhận một lần
                if len(givers) == len(loop) and givers == {b for _, b in loop}:
                    for a, b in loop:
                        succ[b] = a
                        pred[a] = b
                    break
            seen[(x, y)] = len(events)
            events.append((x, y))
            old = pred[y]
            if succ[y] == old and old != y:  # y đang ở trong một cặp
                pair(x, y)
                succ[old] = pred[old] = old
                x = old
                continue
            rest = []  # y ở một mình hoặc trong chu trình lẻ
            z = succ[y]
            while z != y:
                rest.append(z)
                z = succ[z]
            for i in range(0, len(rest), 2):
                pair(rest[i], rest[i + 1])
            pair(x, y)
            break

    odd, single, seen_v = [], [], [False] * n
    for x in range(n):
        if seen_v[x]:
            continue
        cyc = [x]
        seen_v[x] = True
        while succ[cyc[-1]] != x:
            cyc.append(succ[cyc[-1]])
            seen_v[cyc[-1]] = True
        if len(cyc) == 1:
            single.append(x)
        elif len(cyc) % 2:
            odd.append(cyc)
    return StablePartition(succ, odd, single)


def near_stable(prefs: Prefs, rounds: int = 50) -> tuple[list[int], int]:
    """Ghép cặp ít cặp chặn (heuristic) và số cặp chặn của nó.

    Mỗi chu trình lẻ bỏ ra một người, phần còn lại ghép đôi; người dư ghép với nhau nếu được, rồi
    cải thiện cục bộ. Bài toán cực tiểu số cặp chặn là NP-khó nên không khẳng định tối ưu.
    """
    part = stable_partition(prefs)
    rank = rank_matrix(prefs)
    n = len(prefs)
    partner = [-1] * n
    for x in range(n):
        if part.succ[x] != x and part.succ[part.succ[x]] == x:
            partner[x] = part.succ[x]
    spare = list(part.single)
    for cyc in part.odd:
        spare.append(cyc[0])
        for i in range(1, len(cyc), 2):
            partner[cyc[i]], partner[cyc[i + 1]] = cyc[i + 1], cyc[i]
    for i, x in enumerate(spare):
        if partner[x] < 0:
            y = next((z for z in spare[i + 1:] if partner[z] < 0 and rank[x, z] != UNACCEPTABLE), -1)
            if y >= 0:
                partner[x], partner[y] = y, x
    best = len(roommate_blocking_pairs(prefs, partner))
    for _ in range(rounds):
        trial_best, trial = best, None
        for x, y in roommate_blocking_pairs(prefs, partner):  # thử thỏa mãn từng cặp chặn
            cand = list(partner)
            a, b = cand[x], cand[y]
            cand[x], cand[y] = y, x
            for z in (a, b):
                if z >= 0:
                    cand[z] = -1
            if a >= 0 and b >= 0 and rank[a, b] != UNACCEPTABLE:
                cand[a], cand[b] = b, a
            value = len(roommate_blocking_pairs(prefs, cand))
            if value < trial_best and cand.count(-1) <= partner.count(-1):
                trial_best, trial = value, cand
        if trial is None:
            break
        partner, best = trial, trial_best
    return partner, best
