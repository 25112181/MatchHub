"""Kiểm chứng độc lập: cặp chặn, chỉ số so sánh và lời giải thích (F2, F3)."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any, Sequence

import numpy as np

from ._accel import jit
from .instance import UNACCEPTABLE, Instance, IntArray


def feasibility_errors(inst: Instance, assigned: Sequence[int]) -> list[str]:
    """Các vi phạm: cặp không chấp nhận được hoặc vượt chỉ tiêu."""
    errors = []
    used = [0] * inst.m
    for s, p in enumerate(assigned):
        if p < 0:
            continue
        used[p] += 1
        if not inst.acceptable(s, p):
            errors.append(f"cặp ({s}, {p}) không chấp nhận được")
    errors += [f"vị trí {p} vượt chỉ tiêu" for p in range(inst.m) if used[p] > inst.quota[p]]
    return errors


def blocking_pairs(inst: Instance, assigned: Sequence[int]) -> list[tuple[int, int]]:
    """Mọi cặp chặn, kiểm tra trực tiếp theo định nghĩa."""
    rank = inst.position_rank
    used = [0] * inst.m
    worst = [-1] * inst.m
    for s, p in enumerate(assigned):
        if p >= 0:
            used[p] += 1
            worst[p] = max(worst[p], int(rank[p, s]))
    pairs = []
    for s, lst in enumerate(inst.student_prefs):
        for p in lst:
            if p == assigned[s]:
                break
            r = int(rank[p, s])
            if r != UNACCEPTABLE and inst.quota[p] > 0 and (used[p] < inst.quota[p] or r < worst[p]):
                pairs.append((s, int(p)))
    return pairs


@jit
def _count_blocking(pref: IntArray, rank: IntArray, quota: IntArray, assigned: IntArray) -> int:
    m = rank.shape[0]
    used = np.zeros(m, np.int32)
    worst = np.full(m, -1, np.int32)
    for s in range(assigned.size):
        p = assigned[s]
        if p >= 0:
            used[p] += 1
            worst[p] = max(worst[p], rank[p, s])
    total = 0
    for s in range(assigned.size):
        for j in range(pref.shape[1]):
            p = pref[s, j]
            if p < 0 or p == assigned[s]:
                break
            r = rank[p, s]
            if r != UNACCEPTABLE and quota[p] > 0 and (used[p] < quota[p] or r < worst[p]):
                total += 1
    return total


def count_blocking_pairs(inst: Instance, assigned: Sequence[int]) -> int:
    return int(_count_blocking(inst.student_table, inst.position_rank, inst.quota_array,
                               np.asarray(assigned, dtype=np.int32)))


def is_stable(inst: Instance, assigned: Sequence[int]) -> bool:
    return not feasibility_errors(inst, assigned) and count_blocking_pairs(inst, assigned) == 0


def utility_matrix(inst: Instance, alpha: float = 0.5) -> IntArray:
    """Lợi ích nguyên ``u[s, p] ∈ [1, 1000]`` với cặp chấp nhận được, ``0`` với cặp còn lại.

    Mỗi bên cho điểm tuyến tính theo thứ hạng: đầu danh sách 1, cuối danh sách ``1/độ dài``;
    ``alpha`` là trọng số của phía sinh viên. Dùng số nguyên để so sánh chính xác.
    """
    if not 0 <= alpha <= 1:
        raise ValueError("alpha phải thuộc [0, 1]")
    sr, pr = inst.student_rank, inst.position_rank.T
    ok = (sr != UNACCEPTABLE) & (pr != UNACCEPTABLE)
    ls = np.array([max(len(x), 1) for x in inst.student_prefs]).reshape(-1, 1)
    lp = np.array([max(len(x), 1) for x in inst.position_prefs]).reshape(1, -1)
    score = alpha * (1 - np.where(ok, sr, 0) / ls) + (1 - alpha) * (1 - np.where(ok, pr, 0) / lp)
    value = np.maximum(1, np.rint(1000 * score)).astype(np.int32)
    return np.asarray(np.where(ok, value, 0), dtype=np.int32)


@dataclass(frozen=True)
class Metrics:
    matched: int
    utility: int
    blocking: int
    student_rank: float
    position_rank: float
    first_choice: int

    def as_dict(self) -> dict[str, Any]:
        return asdict(self)


def metrics(inst: Instance, assigned: Sequence[int], utility: IntArray) -> Metrics:
    """Chỉ số so sánh các chế độ. Thứ hạng trung bình tính từ 1, trên người được ghép."""
    pairs = [(s, p) for s, p in enumerate(assigned) if p >= 0]
    k = max(len(pairs), 1)
    ranks = [int(inst.student_rank[s, p]) for s, p in pairs]
    return Metrics(
        matched=len(pairs),
        utility=sum(int(utility[s, p]) for s, p in pairs),
        blocking=count_blocking_pairs(inst, assigned),
        student_rank=sum(r + 1 for r in ranks) / k,
        position_rank=sum(int(inst.position_rank[p, s]) + 1 for s, p in pairs) / k,
        first_choice=sum(r == 0 for r in ranks),
    )


def explain(inst: Instance, assigned: Sequence[int], s: int) -> list[dict[str, Any]]:
    """Lý do ``s`` không nhận được từng nguyện vọng cao hơn chỗ hiện tại.

    ``reason``: ``not_ranked`` (vị trí không xếp hạng ``s``), ``no_quota``, ``full`` (đủ chỉ tiêu
    bằng người ưu tiên hơn) hoặc ``blocking`` (kết quả không ổn định tại cặp này).
    """
    rank = inst.position_rank
    out: list[dict[str, Any]] = []
    for i, p in enumerate(inst.student_prefs[s]):
        if p == assigned[s]:
            break
        holders = sorted((t for t, q in enumerate(assigned) if q == p), key=lambda t: int(rank[p, t]))
        r = int(rank[p, s])
        item: dict[str, Any] = {"position": int(p), "wish": i + 1, "holders": holders}
        if r == UNACCEPTABLE:
            item["reason"] = "not_ranked"
        elif inst.quota[p] == 0:
            item["reason"] = "no_quota"
        else:
            item["rank"] = r + 1
            item["cutoff"] = int(rank[p, holders[-1]]) + 1 if holders else None
            full = len(holders) >= inst.quota[p] and r > int(rank[p, holders[-1]])
            item["reason"] = "full" if full else "blocking"
        out.append(item)
    return out
