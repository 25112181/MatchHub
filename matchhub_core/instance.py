"""Mô hình dữ liệu của bài toán ghép cặp hai phía có chỉ tiêu."""

from __future__ import annotations

from dataclasses import dataclass, field
from functools import cached_property
from typing import Sequence

import numpy as np
import numpy.typing as npt

IntArray = npt.NDArray[np.int32]

#: Thứ hạng gán cho cặp không chấp nhận được.
UNACCEPTABLE = np.iinfo(np.int32).max


class InvalidInstance(ValueError):
    """Dữ liệu vào sai; ``errors`` liệt kê mọi lỗi tìm thấy."""

    def __init__(self, errors: list[str]):
        super().__init__("; ".join(errors))
        self.errors = errors


@dataclass(frozen=True)
class Instance:
    """``n`` sinh viên, ``m`` vị trí.

    ``student_prefs[s]`` là danh sách vị trí, thích nhất đứng đầu; ``position_prefs[p]`` là danh
    sách sinh viên, ưu tiên nhất đứng đầu; ``quota[p]`` là chỉ tiêu. Cặp ``(s, p)`` là cạnh của đồ
    thị hai phía khi và chỉ khi mỗi bên có mặt trong danh sách của bên kia.
    """

    student_prefs: Sequence[Sequence[int]]
    position_prefs: Sequence[Sequence[int]]
    quota: Sequence[int] = field(default=())

    def __post_init__(self) -> None:
        if len(self.quota) == 0:
            object.__setattr__(self, "quota", [1] * len(self.position_prefs))
        errors = self._validate()
        if errors:
            raise InvalidInstance(errors)

    def _validate(self) -> list[str]:
        errors: list[str] = []
        n, m = len(self.student_prefs), len(self.position_prefs)
        if len(self.quota) != m:
            errors.append(f"có {m} vị trí nhưng {len(self.quota)} chỉ tiêu")
        for p, q in enumerate(self.quota):
            if q < 0:
                errors.append(f"chỉ tiêu của vị trí {p} là số âm")
        sides = (("sinh viên", self.student_prefs, m), ("vị trí", self.position_prefs, n))
        for name, prefs, bound in sides:
            for i, lst in enumerate(prefs):
                arr = np.asarray(lst, dtype=np.int64)
                if arr.size == 0:
                    continue
                if arr.min() < 0 or arr.max() >= bound:
                    errors.append(f"danh sách của {name} {i} có chỉ số ngoài phạm vi")
                elif np.unique(arr).size != arr.size:
                    errors.append(f"danh sách của {name} {i} có phần tử lặp")
        return errors

    @property
    def n(self) -> int:
        return len(self.student_prefs)

    @property
    def m(self) -> int:
        return len(self.position_prefs)

    @cached_property
    def position_rank(self) -> IntArray:
        """Ma trận ``m × n``: thứ hạng (từ 0) của sinh viên tại vị trí."""
        rank = np.full((self.m, self.n), UNACCEPTABLE, dtype=np.int32)
        for p, lst in enumerate(self.position_prefs):
            rank[p, np.asarray(lst, dtype=np.int64)] = np.arange(len(lst), dtype=np.int32)
        return rank

    @cached_property
    def student_rank(self) -> IntArray:
        """Ma trận ``n × m``: thứ hạng (từ 0) của vị trí trong nguyện vọng của sinh viên."""
        rank = np.full((self.n, self.m), UNACCEPTABLE, dtype=np.int32)
        for s, lst in enumerate(self.student_prefs):
            rank[s, np.asarray(lst, dtype=np.int64)] = np.arange(len(lst), dtype=np.int32)
        return rank

    @cached_property
    def student_table(self) -> IntArray:
        return _pad(self.student_prefs)

    @cached_property
    def position_table(self) -> IntArray:
        return _pad(self.position_prefs)

    @cached_property
    def quota_array(self) -> IntArray:
        return np.asarray(self.quota, dtype=np.int32)

    def acceptable(self, s: int, p: int) -> bool:
        return bool(
            self.student_rank[s, p] != UNACCEPTABLE and self.position_rank[p, s] != UNACCEPTABLE
        )

    def edges(self) -> list[list[int]]:
        """Danh sách kề phía sinh viên của đồ thị chấp nhận được."""
        return [[int(p) for p in lst if self.acceptable(s, int(p))]
                for s, lst in enumerate(self.student_prefs)]


def _pad(prefs: Sequence[Sequence[int]]) -> IntArray:
    width = max((len(x) for x in prefs), default=0)
    table = np.full((len(prefs), max(width, 1)), -1, dtype=np.int32)
    for i, lst in enumerate(prefs):
        table[i, : len(lst)] = lst
    return table
