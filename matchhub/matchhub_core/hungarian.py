"""Thuật toán Hungary ``O(n³)`` cho bài toán phân công cực đại, kèm nghiệm đối ngẫu (T3)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import numpy as np
import numpy.typing as npt

from ._accel import jit
from .instance import Instance, IntArray

FloatArray = npt.NDArray[np.float64]


@dataclass
class AssignmentResult:
    """``u[i] + v[j] >= c[i, j]``, dấu bằng trên các cặp được chọn; ``value = Σu + Σv``."""

    row_to_col: list[int]
    value: float
    u: FloatArray
    v: FloatArray


def _solve(cost: FloatArray) -> tuple[Any, Any, Any]:
    """Cực tiểu chi phí, ``n <= m``. Thêm từng hàng bằng đường tăng ngắn nhất (kiểu Dijkstra).

    Bất biến: ``cost[i, j] - u[i] - v[j] >= 0``, bằng 0 trên cặp đã ghép; ``v <= 0`` và cột chưa
    ghép có ``v = 0``. Chỉ số dịch 1, cột 0 là cột giả chứa hàng đang thêm.
    """
    n, m = cost.shape
    inf = np.inf
    u = np.zeros(n + 1)
    v = np.zeros(m + 1)
    owner = np.zeros(m + 1, np.int64)
    way = np.zeros(m + 1, np.int64)
    minv = np.empty(m + 1)
    used = np.empty(m + 1, np.bool_)
    for i in range(1, n + 1):
        owner[0] = i
        j0 = 0
        minv[:] = inf
        used[:] = False
        while True:
            used[j0] = True
            i0 = owner[j0]
            delta = inf
            j1 = 0
            ui = u[i0]
            for j in range(1, m + 1):
                if not used[j]:
                    cur = cost[i0 - 1, j - 1] - ui - v[j]
                    if cur < minv[j]:
                        minv[j] = cur
                        way[j] = j0
                    if minv[j] < delta:
                        delta = minv[j]
                        j1 = j
            for j in range(m + 1):
                if used[j]:
                    u[owner[j]] += delta
                    v[j] -= delta
                else:
                    minv[j] -= delta
            j0 = j1
            if owner[j0] == 0:
                break
        while j0:
            j1 = way[j0]
            owner[j0] = owner[j1]
            j0 = j1
    return owner[1:], u[1:], v[1:]


_solve_fast = jit(_solve)


def assignment(profit: npt.ArrayLike, fast: bool = True) -> AssignmentResult:
    """Phân công cực đại tổng lợi ích, ghép hết phía nhỏ hơn. ``fast=False`` chạy Python thuần."""
    c = np.asarray(profit, dtype=np.float64)
    if c.ndim != 2:
        raise ValueError("ma trận lợi ích phải có hai chiều")
    if not np.isfinite(c).all():
        raise ValueError("ma trận lợi ích có giá trị không hữu hạn")
    n, m = c.shape
    if n == 0 or m == 0:
        return AssignmentResult([-1] * n, 0.0, np.zeros(n), np.zeros(m))
    flip = n > m
    cost = np.ascontiguousarray(-(c.T if flip else c))
    owner, a, b = (_solve_fast if fast else _solve)(cost)
    row_to_col = [-1] * n
    for j, i in enumerate(owner):
        if i > 0:
            if flip:
                row_to_col[j] = int(i) - 1
            else:
                row_to_col[int(i) - 1] = j
    u, v = (-b, -a) if flip else (-a, -b)
    value = float(sum(c[i, j] for i, j in enumerate(row_to_col) if j >= 0))
    return AssignmentResult(row_to_col, value, u, v)


def certificate_errors(profit: npt.ArrayLike, res: AssignmentResult, tol: float = 1e-6) -> list[str]:
    """Kiểm tra nghiệm đối ngẫu: khả thi và giá trị bằng nhau thì phương án là tối ưu."""
    c = np.asarray(profit, dtype=np.float64)
    errors = []
    if c.size and float((c - res.u[:, None] - res.v[None, :]).max()) > tol:
        errors.append("tồn tại u + v < c")
    small = res.v if c.shape[0] <= c.shape[1] else res.u
    if small.size and float(small.min()) < -tol:
        errors.append("thế vị của phía thừa bị âm")
    if abs(float(res.u.sum() + res.v.sum()) - res.value) > tol * max(1.0, abs(res.value)):
        errors.append("giá trị đối ngẫu khác giá trị gốc")
    return errors


def max_utility_matching(inst: Instance, utility: IntArray) -> list[int]:
    """Ghép cặp cực đại tổng lợi ích có chỉ tiêu.

    Mỗi vị trí được nhân bản theo chỉ tiêu. Cặp không chấp nhận được có lợi ích 0; được chọn thì
    hiểu là "không ghép". Vì lợi ích của cặp hợp lệ dương nên phép quy này giữ nguyên tối ưu.
    """
    seats = [p for p in range(inst.m) for _ in range(min(inst.quota[p], inst.n))]
    if not seats or inst.n == 0:
        return [-1] * inst.n
    res = assignment(utility[:, seats])
    out = [-1] * inst.n
    for s, j in enumerate(res.row_to_col):
        if j >= 0 and utility[s, seats[j]] > 0:
            out[s] = seats[j]
    return out
