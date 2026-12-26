"""Thuật toán Gale–Shapley có chỉ tiêu, hai chiều đề nghị (T1)."""

from __future__ import annotations

import heapq
from dataclasses import dataclass, field

import numpy as np

from ._accel import jit
from .instance import UNACCEPTABLE, Instance, IntArray


@dataclass
class MatchResult:
    """``assigned[s]`` là vị trí của sinh viên ``s``, hoặc ``-1``."""

    assigned: list[int]
    proposals: int = 0
    trace: list[dict[str, int | str]] = field(default_factory=list)

    def by_position(self, m: int) -> list[list[int]]:
        out: list[list[int]] = [[] for _ in range(m)]
        for s, p in enumerate(self.assigned):
            if p >= 0:
                out[p].append(s)
        return out


def student_optimal_python(inst: Instance, trace: bool = False) -> MatchResult:
    """Bản Python thuần, dùng làm đối chứng và để ghi lại từng bước.

    Bất biến: (I1) mỗi vị trí giữ nhiều nhất ``q`` người và chỉ đổi lấy người tốt hơn;
    (I2) mọi vị trí đã từ chối ``s`` đều đang giữ đủ ``q`` người được ưu tiên hơn ``s``.
    """
    rank = inst.position_rank
    nxt = [0] * inst.n
    assigned = [-1] * inst.n
    held: list[list[tuple[int, int]]] = [[] for _ in range(inst.m)]  # đống cực đại theo hạng
    log: list[dict[str, int | str]] = []
    count = 0
    stack = list(range(inst.n - 1, -1, -1))
    while stack:
        s = stack.pop()
        while nxt[s] < len(inst.student_prefs[s]):
            p = int(inst.student_prefs[s][nxt[s]])
            nxt[s] += 1
            r = int(rank[p, s])
            if r == UNACCEPTABLE or inst.quota[p] == 0:
                continue
            count += 1
            if len(held[p]) < inst.quota[p]:
                heapq.heappush(held[p], (-r, s))
                assigned[s] = p
                if trace:
                    log.append({"student": s, "position": p, "action": "accept", "out": -1})
                break
            if r < -held[p][0][0]:
                _, out = heapq.heapreplace(held[p], (-r, s))
                assigned[out] = -1
                assigned[s] = p
                stack.append(out)
                if trace:
                    log.append({"student": s, "position": p, "action": "replace", "out": out})
                break
            if trace:
                log.append({"student": s, "position": p, "action": "reject", "out": -1})
    return MatchResult(assigned, count, log)


@jit
def _student_kernel(pref: IntArray, rank: IntArray, quota: IntArray) -> tuple[IntArray, int]:
    n, width = pref.shape
    m = rank.shape[0]
    start = np.zeros(m + 1, np.int64)
    for p in range(m):
        start[p + 1] = start[p] + quota[p]
    heap = np.empty(start[m], np.int32)  # sinh viên, xếp theo đống cực đại của hạng
    size = np.zeros(m, np.int32)
    assigned = np.full(n, -1, np.int32)
    nxt = np.zeros(n, np.int32)
    count = 0
    for s0 in range(n):
        s = s0
        while s >= 0:
            out = -1
            placed = False
            while nxt[s] < width:
                p = pref[s, nxt[s]]
                if p < 0:
                    break
                nxt[s] += 1
                r = rank[p, s]
                if r == UNACCEPTABLE or quota[p] == 0:
                    continue
                count += 1
                base = start[p]
                if size[p] < quota[p]:
                    i = size[p]
                    size[p] += 1
                    while i > 0:
                        parent = (i - 1) // 2
                        if rank[p, heap[base + parent]] >= r:
                            break
                        heap[base + i] = heap[base + parent]
                        i = parent
                    heap[base + i] = s
                    placed = True
                elif r < rank[p, heap[base]]:
                    out = heap[base]
                    i = 0
                    k = size[p]
                    while True:
                        c = 2 * i + 1
                        if c >= k:
                            break
                        if c + 1 < k and rank[p, heap[base + c + 1]] > rank[p, heap[base + c]]:
                            c += 1
                        if rank[p, heap[base + c]] <= r:
                            break
                        heap[base + i] = heap[base + c]
                        i = c
                    heap[base + i] = s
                    placed = True
                if placed:
                    assigned[s] = p
                    break
            if out >= 0:
                assigned[out] = -1
            s = out
    return assigned, count


def student_optimal(inst: Instance) -> MatchResult:
    """Ghép cặp ổn định tốt nhất cho sinh viên, ``O(|E| log q)``."""
    assigned, count = _student_kernel(inst.student_table, inst.position_rank, inst.quota_array)
    return MatchResult([int(x) for x in assigned], int(count))


@jit
def _position_kernel(pref: IntArray, rank: IntArray, quota: IntArray) -> tuple[IntArray, int]:
    m, width = pref.shape
    n = rank.shape[0]
    assigned = np.full(n, -1, np.int32)
    need = quota.copy()
    nxt = np.zeros(m, np.int32)
    stack = np.empty(m + n + 1, np.int32)
    top = 0
    for p in range(m - 1, -1, -1):
        stack[top] = p
        top += 1
    count = 0
    while top > 0:
        top -= 1
        p = stack[top]
        while need[p] > 0 and nxt[p] < width:
            s = pref[p, nxt[p]]
            if s < 0:
                break
            nxt[p] += 1
            if rank[s, p] == UNACCEPTABLE:
                continue
            count += 1
            old = assigned[s]
            if old < 0 or rank[s, p] < rank[s, old]:
                assigned[s] = p
                need[p] -= 1
                if old >= 0:
                    need[old] += 1
                    if need[old] == 1 and old != p:
                        stack[top] = old
                        top += 1
    return assigned, count


def position_optimal(inst: Instance) -> MatchResult:
    """Ghép cặp ổn định tốt nhất cho phía vị trí (vị trí đề nghị)."""
    assigned, count = _position_kernel(inst.position_table, inst.student_rank, inst.quota_array)
    return MatchResult([int(x) for x in assigned], int(count))
