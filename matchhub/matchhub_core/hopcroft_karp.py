"""Hopcroft–Karp cho ghép cặp cực đại có chỉ tiêu, kèm chứng nhận Hall/Kőnig (T2)."""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass
from typing import Sequence


@dataclass
class CardinalityResult:
    """``deficient`` là tập ``Z`` với ``|Z| - q(N(Z))`` đúng bằng số sinh viên không được ghép."""

    assigned: list[int]
    size: int
    phases: int
    deficient: list[int]
    neighbours: list[int]


def maximum_matching(adj: Sequence[Sequence[int]], quota: Sequence[int]) -> CardinalityResult:
    """Ghép cặp nhiều cạnh nhất.

    Vị trí chỉ tiêu ``q`` tương đương ``q`` bản sao một chỗ; thay vì nhân bản, thuật toán lưu tập
    người đang giữ của từng vị trí, nên bộ nhớ vẫn là ``O(|V| + |E|)``.
    """
    n, m = len(adj), len(quota)
    assigned = [-1] * n
    held: list[set[int]] = [set() for _ in range(m)]
    size = phases = 0
    while True:
        level = [-1] * n
        queue = deque(s for s in range(n) if assigned[s] < 0)
        for s in queue:
            level[s] = 0
        limit = -1
        depth = [-1] * m  # tầng của sinh viên đầu tiên chạm tới vị trí
        while queue:
            s = queue.popleft()
            if limit >= 0 and level[s] > limit:
                break
            for p in adj[s]:
                if depth[p] >= 0 or p == assigned[s]:
                    continue
                depth[p] = level[s]
                if len(held[p]) < quota[p]:
                    limit = level[s]
                for t in held[p]:
                    if level[t] < 0:
                        level[t] = level[s] + 1
                        queue.append(t)
        if limit < 0:
            break
        phases += 1
        size += _augment(adj, quota, assigned, held, level, depth)
    z = _alternating_reach(adj, assigned, held)
    neighbours = sorted({p for s in z for p in adj[s]})
    return CardinalityResult(assigned, size, phases, z, neighbours)


def _augment(adj: Sequence[Sequence[int]], quota: Sequence[int], assigned: list[int],
             held: list[set[int]], level: list[int], depth: list[int]) -> int:
    """Tìm tập đường tăng ngắn nhất, rời nhau, cực đại theo bao hàm (DFS dùng ngăn xếp)."""
    ptr = [0] * len(adj)
    waiting: dict[int, list[int]] = {}
    gained = 0
    for root in range(len(adj)):
        if assigned[root] >= 0:
            continue
        path: list[tuple[int, int]] = []  # (s, p): s sẽ chuyển sang p
        s = root
        while True:
            advanced = False
            while ptr[s] < len(adj[s]):
                p = adj[s][ptr[s]]
                if p == assigned[s] or depth[p] != level[s]:
                    ptr[s] += 1
                    continue
                if len(held[p]) < quota[p]:
                    path.append((s, p))
                    _apply(path, assigned, held)
                    gained += 1
                    s = -1
                    break
                pool = waiting.get(p)
                if pool is None:
                    pool = waiting[p] = list(held[p])
                nxt = -1
                while pool:
                    t = pool.pop()
                    if assigned[t] == p and level[t] == level[s] + 1:
                        nxt = t
                        break
                if nxt >= 0:
                    path.append((s, p))
                    s = nxt
                    advanced = True
                    break
                ptr[s] += 1
            if s < 0:
                break
            if advanced:
                continue
            if not path:
                break
            s, _ = path.pop()  # quay lui; ptr[s] giữ nguyên để thử người giữ khác
    return gained


def _apply(path: list[tuple[int, int]], assigned: list[int], held: list[set[int]]) -> None:
    for s, p in reversed(path):
        if assigned[s] >= 0:
            held[assigned[s]].discard(s)
        assigned[s] = p
        held[p].add(s)


def _alternating_reach(adj: Sequence[Sequence[int]], assigned: list[int],
                       held: list[set[int]]) -> list[int]:
    stack = [s for s in range(len(adj)) if assigned[s] < 0]
    seen = set(stack)
    while stack:
        s = stack.pop()
        for p in adj[s]:
            for t in held[p]:
                if t not in seen:
                    seen.add(t)
                    stack.append(t)
    return sorted(seen)
