# MatchHub

Ghép cặp thực tập và phân phòng ký túc xá theo nguyện vọng của cả hai phía.
Đề tài 23, bài tập lớn học phần Toán rời rạc, Trường Đại học Việt Nhật – ĐHQGHN.

## Chạy sản phẩm

Cần Python 3.11 trở lên. Giao diện đã dựng sẵn trong `web/dist`, không cần Node.

```bash
python -m venv .venv
.venv\Scripts\activate          # Windows;  macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
python run.py                   # mở http://localhost:8000
```

Lần chạy đầu tạo tệp `matchhub.db` với dữ liệu giả. Muốn làm lại từ đầu thì xóa tệp này.

| Vai trò | Tên đăng nhập | Mật khẩu |
|---|---|---|
| Vai trò | Tên đăng nhập | Mật khẩu |
|---|---|---|
| Sinh viên | `sv001` … `sv024` | `matchhub` (demo) |
| Doanh nghiệp | `dn1` … `dn6` | `matchhub` (demo) |
| Nhà trường | `admin` | Tự đặt qua `MATCHHUB_ADMIN_PASSWORD` |

**Bảo mật khi triển khai công khai:** tài khoản admin có mật khẩu riêng, không có nút đăng nhập nhanh.
Trước lần khởi tạo dữ liệu đầu tiên, bắt buộc đặt `MATCHHUB_ADMIN_PASSWORD` dài ít nhất 12 ký tự.
Tài khoản sinh viên/doanh nghiệp là dữ liệu giả để dùng thử; mật khẩu demo mặc định là `matchhub`.
Có thể đổi mật khẩu demo bằng `MATCHHUB_DEMO_PASSWORD`.

Chạy với PostgreSQL: `DB_PASSWORD=… docker compose up --build`. Khi dùng Render, có thể tạo dịch vụ
web và cơ sở dữ liệu từ tệp `render.yaml`; Render sẽ yêu cầu tự nhập `MATCHHUB_ADMIN_PASSWORD`.

## Cấu trúc

| Thư mục | Nội dung |
|---|---|
| `matchhub_core/` | Lõi thuật toán tự cài đặt, không phụ thuộc lớp dịch vụ |
| `server/` | REST API (FastAPI), cơ sở dữ liệu, phân quyền. Tài liệu API: `/docs` |
| `web/` | Giao diện React + TypeScript |
| `lean/` | Chứng minh Gale–Shapley bằng Lean 4 |
| `tests/` | Kiểm thử đơn vị, đối chứng, thuộc tính và API |
| `experiments/` | Thực nghiệm; kết quả trong `experiments/results` |
| `data/` | Tệp CSV mẫu để nhập thử |

| Yêu cầu | Tệp |
|---|---|
| T1 Gale–Shapley | `matchhub_core/gale_shapley.py`, `lean/GaleShapley.lean` |
| T2 Hopcroft–Karp, Hall | `matchhub_core/hopcroft_karp.py` |
| T3 Hungary | `matchhub_core/hungarian.py` |
| T4, T5 | `tests/test_two_sided.py`, thực nghiệm `manipulation` |
| T6 phép quay, nghiệm công bằng | `matchhub_core/rotations.py`, `maxflow.py` |
| T7 Irving, phân hoạch Tan | `matchhub_core/roommates.py` |
| F3 giải thích | `matchhub_core/verify.py` |
| F4 ký túc xá, F6 tỷ lệ ngành | `matchhub_core/dormitory.py`, `diversity.py` |

## Kiểm thử và thực nghiệm

```bash
pip install -r requirements-dev.txt
pytest                                   # toàn bộ kiểm thử
NUMBA_DISABLE_JIT=1 pytest --cov         # độ phủ nhánh (PowerShell: $env:NUMBA_DISABLE_JIT=1; pytest --cov)
mypy                                     # kiểm tra kiểu
python scripts/mutate.py matchhub_core/hopcroft_karp.py matchhub_core/rotations.py
python experiments/run_all.py            # chạy lại mọi số liệu trong báo cáo
python experiments/plots.py              # vẽ lại hình từ số liệu
cd lean && lake build                    # cần elan: https://github.com/leanprover/elan
cd web && npm ci && npm run build        # dựng lại giao diện
```

## Dữ liệu

Toàn bộ dữ liệu là tổng hợp, sinh từ hạt giống cố định; tên người và doanh nghiệp là giả. Không dùng
dữ liệu cá nhân thật.
