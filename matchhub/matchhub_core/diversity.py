"""Ràng buộc đa dạng và ghép cặp ít cặp chặn nhất bằng quy hoạch nguyên HiGHS (F6)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Sequence

import numpy as np
from scipy.optimize import Bounds, LinearConstraint, milp
from scipy.sparse import csr_matrix

from .instance import Instance


@dataclass(frozen=True)
class Rule:
    """Ít nhất ``ratio`` số người nhận tại doanh nghiệp ``company`` thuộc ngành ``major``."""

    company: int
    major: str
    ratio: float


@dataclass
class DiversityResult:
    """``lower``, ``upper``: cận của số cặp chặn nhỏ nhất; bằng nhau là tối ưu đã chứng nhận."""

    assigned: list[int] | None
    status: str
    lower: int
    upper: int | None

    @property
    def gap(self) -> float | None:
        if self.upper is None:
            return None
        return (self.upper - self.lower) / max(1e-9, abs(self.upper)) if self.upper else 0.0


def rule_violations(assigned: Sequence[int], company_of: Sequence[int], majors: Sequence[str],
                    rules: Sequence[Rule]) -> list[dict[str, float | int | str]]:
    out: list[dict[str, float | int | str]] = []
    for rule in rules:
        staff = [s for s, p in enumerate(assigned) if p >= 0 and company_of[p] == rule.company]
        have = sum(majors[s] == rule.major for s in staff)
        if have < rule.ratio * len(staff) - 1e-9:
            out.append({"company": rule.company, "major": rule.major, "ratio": rule.ratio,
                        "have": have, "total": len(staff)})
    return out


def min_blocking_with_rules(inst: Instance, company_of: Sequence[int], majors: Sequence[str],
                            rules: Sequence[Rule], min_matched: int = 0,
                            time_limit: float = 30.0) -> DiversityResult:
    """Cực tiểu số cặp chặn với các ràng buộc tỷ lệ ngành.

    Biến ``x[s,p]`` (ghép) và ``b[s,p]`` (được phép chặn). Với mỗi cặp chấp nhận được::

        q_p · Σ_{p' ⪰_s p} x[s,p'] + Σ_{s' ≻_p s} x[s',p] + q_p · b[s,p] ≥ q_p

    Nếu ``b = 0`` thì hoặc ``s`` có chỗ không kém ``p``, hoặc ``p`` đã đủ ``q_p`` người ưu tiên
    hơn ``s``: đúng là điều kiện không chặn. ``min_matched`` là số người tối thiểu phải ghép.
    """
    adj = inst.edges()
    pairs = [(s, p) for s in range(inst.n) for p in adj[s] if inst.quota[p] > 0]
    k = len(pairs)
    if k == 0:
        if min_matched > 0:
            return DiversityResult(None, "infeasible", 0, None)
        return DiversityResult([-1] * inst.n, "optimal", 0, 0)
    index = {e: i for i, e in enumerate(pairs)}
    rows: list[int] = []
    cols: list[int] = []
    vals: list[float] = []
    lo: list[float] = []
    hi: list[float] = []

    def add(terms: list[tuple[int, float]], low: float, high: float) -> None:
        for j, a in terms:
            rows.append(len(lo))
            cols.append(j)
            vals.append(a)
        lo.append(low)
        hi.append(high)

    at: list[list[int]] = [[] for _ in range(inst.m)]
    for s, p in pairs:
        at[p].append(s)
    rank = inst.position_rank
    for s in range(inst.n):
        add([(index[s, p], 1.0) for p in adj[s] if (s, p) in index], 0, 1)
    for p in range(inst.m):
        at[p].sort(key=lambda s: int(rank[p, s]))
        q = float(inst.quota[p])
        add([(index[s, p], 1.0) for s in at[p]], 0, q)
        for i, s in enumerate(at[p]):
            terms = [(index[t, p], 1.0) for t in at[p][:i]]
            for p2 in adj[s]:
                if (s, p2) in index:
                    terms.append((index[s, p2], q))
                if p2 == p:
                    break
            terms.append((k + index[s, p], q))
            add(terms, q, np.inf)
    for rule in rules:
        add([(i, (1.0 if majors[s] == rule.major else 0.0) - rule.ratio)
             for i, (s, p) in enumerate(pairs) if company_of[p] == rule.company], -1e-9, np.inf)
    if min_matched:
        add([(i, 1.0) for i in range(k)], min_matched, np.inf)

    matrix = csr_matrix((vals, (rows, cols)), shape=(len(lo), 2 * k))
    cost = np.concatenate([np.zeros(k), np.ones(k)])
    res = milp(cost, constraints=LinearConstraint(matrix, lo, hi), integrality=np.ones(2 * k),
               bounds=Bounds(0, 1), options={"time_limit": time_limit})
    if res.status == 2:
        return DiversityResult(None, "infeasible", 0, None)
    bound = getattr(res, "mip_dual_bound", None)
    lower = max(0, int(np.ceil((bound if bound is not None and np.isfinite(bound) else 0) - 1e-6)))
    if res.x is None:
        return DiversityResult(None, "timeout", lower, None)
    assigned = [-1] * inst.n
    for i, (s, p) in enumerate(pairs):
        if res.x[i] > 0.5:
            assigned[s] = p
    upper = int(round(res.fun))
    return DiversityResult(assigned, "optimal" if res.status == 0 else "feasible",
                           upper if res.status == 0 else lower, upper)
