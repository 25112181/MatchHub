"""Bọc ``numba.njit``: nếu máy không có Numba thì chạy bằng Python thuần."""

from __future__ import annotations

from typing import Any, Callable, TypeVar, cast

F = TypeVar("F", bound=Callable[..., Any])

try:
    from numba import njit as _njit

    HAVE_NUMBA = True

    def jit(func: F) -> F:
        return cast(F, _njit(cache=True)(func))

except ImportError:  # pragma: no cover
    HAVE_NUMBA = False

    def jit(func: F) -> F:
        return func
