"""Luồng cực đại Dinic trên đồ thị thưa, dùng cho bao đóng trọng số cực đại (T6)."""

from __future__ import annotations

from collections import deque


class FlowNetwork:
    def __init__(self, n: int):
        self.n = n
        self.adj: list[list[int]] = [[] for _ in range(n)]
        self.to: list[int] = []
        self.cap: list[int] = []

    def add_edge(self, a: int, b: int, cap: int) -> None:
        self.adj[a].append(len(self.to))
        self.to.append(b)
        self.cap.append(cap)
        self.adj[b].append(len(self.to))
        self.to.append(a)
        self.cap.append(0)

    def _levels(self, s: int) -> list[int]:
        level = [-1] * self.n
        level[s] = 0
        queue = deque([s])
        while queue:
            a = queue.popleft()
            for e in self.adj[a]:
                b = self.to[e]
                if self.cap[e] > 0 and level[b] < 0:
                    level[b] = level[a] + 1
                    queue.append(b)
        return level

    def max_flow(self, s: int, t: int) -> int:
        flow = 0
        while True:
            level = self._levels(s)
            if level[t] < 0:
                return flow
            ptr = [0] * self.n
            path: list[int] = []
            a = s
            while True:
                if a == t:
                    push = min(self.cap[e] for e in path)
                    for e in path:
                        self.cap[e] -= push
                        self.cap[e ^ 1] += push
                    flow += push
                    path.clear()
                    a = s
                    continue
                while ptr[a] < len(self.adj[a]):
                    e = self.adj[a][ptr[a]]
                    if self.cap[e] > 0 and level[self.to[e]] == level[a] + 1:
                        break
                    ptr[a] += 1
                if ptr[a] < len(self.adj[a]):
                    path.append(e)
                    a = self.to[e]
                elif path:
                    a = self.to[path.pop() ^ 1]
                    ptr[a] += 1
                else:
                    break

    def source_side(self, s: int) -> set[int]:
        """Phía nguồn của lát cắt cực tiểu, gọi sau ``max_flow``."""
        return {v for v, d in enumerate(self._levels(s)) if d >= 0}


def max_weight_closure(weight: list[int], needs: list[set[int]]) -> set[int]:
    """Tập đóng trọng số lớn nhất: chọn ``v`` thì phải chọn mọi phần tử của ``needs[v]``."""
    k = len(weight)
    net = FlowNetwork(k + 2)
    s, t = k, k + 1
    inf = sum(abs(w) for w in weight) + 1
    for v, w in enumerate(weight):
        if w > 0:
            net.add_edge(s, v, w)
        elif w < 0:
            net.add_edge(v, t, -w)
        for u in needs[v]:
            net.add_edge(v, u, inf)
    net.max_flow(s, t)
    return net.source_side(s) - {s}
