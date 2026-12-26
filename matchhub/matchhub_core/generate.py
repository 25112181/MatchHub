"""Sinh dữ liệu tổng hợp có hạt giống cố định (R4, N1)."""

from __future__ import annotations

import numpy as np
import numpy.typing as npt

from ._accel import jit
from .instance import Instance, IntArray


@jit
def _rim(uniform: np.ndarray, reference: IntArray, phi: float, out: IntArray) -> None:
    """Chèn lặp (RIM): phần tử thứ i chèn cách cuối danh sách j chỗ với xác suất ∝ phi^j."""
    n, m = out.shape
    for a in range(n):
        for i in range(m):
            u = uniform[a, i]
            if phi >= 1.0:
                j = int(u * (i + 1))
            else:
                j = int(np.log1p(-u * (1.0 - phi ** (i + 1))) / np.log(phi))
            j = min(j, i)
            for t in range(i, i - j, -1):
                out[a, t] = out[a, t - 1]
            out[a, i - j] = reference[i]


def mallows(rng: np.random.Generator, count: int, reference: npt.ArrayLike, phi: float) -> IntArray:
    """``count`` hoán vị theo mô hình Mallows; ``phi = 1`` là đều, ``phi → 0`` là trùng tham chiếu."""
    if not 0 < phi <= 1:
        raise ValueError("phi phải thuộc (0, 1]")
    ref = np.asarray(reference, dtype=np.int32)
    out = np.empty((count, ref.size), dtype=np.int32)
    _rim(rng.random((count, ref.size)), ref, phi, out)
    return out


def random_instance(seed: int, n: int, m: int, quota: int = 1, phi_s: float = 1.0,
                    phi_p: float = 1.0, length: int | None = None) -> Instance:
    """Sinh viên xếp hạng vị trí theo Mallows(phi_s), vị trí xếp hạng sinh viên theo Mallows(phi_p).

    ``length`` cắt danh sách của sinh viên; vị trí chỉ xếp hạng người đã đăng ký.
    """
    rng = np.random.default_rng(seed)
    sp = mallows(rng, n, rng.permutation(m), phi_s)
    pp = mallows(rng, m, rng.permutation(n), phi_p)
    if length is not None and length < m:
        sp = sp[:, :length]
        applied = np.zeros((m, n), dtype=bool)
        applied[sp.ravel(), np.repeat(np.arange(n), length)] = True
        return Instance(sp.tolist(), [row[applied[p, row]].tolist() for p, row in enumerate(pp)],
                        [quota] * m)
    return Instance(list(sp), list(pp), [quota] * m)


def random_roommates(seed: int, n: int) -> list[list[int]]:
    rng = np.random.default_rng(seed)
    return [[int(y) for y in rng.permutation(n) if y != x] for x in range(n)]
