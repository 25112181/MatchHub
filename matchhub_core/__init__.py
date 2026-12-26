"""MatchHub – lõi thuật toán ghép cặp, do nhóm tự cài đặt.

Lõi không phụ thuộc lớp dịch vụ hay giao diện. NumPy dùng để chứa dữ liệu, Numba chỉ để
biên dịch vòng lặp nóng. SciPy (HiGHS) chỉ dùng ở phần quy hoạch nguyên của F4 và F6.
"""

from .instance import Instance, InvalidInstance
from .gale_shapley import MatchResult, position_optimal, student_optimal

__all__ = ["Instance", "InvalidInstance", "MatchResult", "position_optimal", "student_optimal"]
__version__ = "1.0.0"
