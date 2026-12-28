# MatchHub – Hệ thống ghép cặp thực tập và phân phòng ký túc xá

Ứng dụng web giải các bài toán phân bổ bằng **lý thuyết ghép cặp trên đồ thị**, kèm lời giải thích cho từng kết quả.

Bài tập lớn học phần **Toán rời rạc** – đề tài 23 – Trường Đại học Việt Nhật, ĐHQGHN (2026).
GV: Phạm Văn Khánh.

- **Web demo:** https://matchhub-web.onrender.com
- **Mã nguồn:** https://github.com/25112181/MatchHub

## Mục lục

1. [Bài toán](#1-bài-toán)
2. [Chức năng theo vai trò](#2-chức-năng-theo-vai-trò)
3. [Các chế độ ghép cặp](#3-các-chế-độ-ghép-cặp)
4. [Thuật toán](#4-thuật-toán)
5. [Kiến trúc](#5-kiến-trúc)
6. [Cài đặt và chạy](#6-cài-đặt-và-chạy)
7. [Hướng dẫn sử dụng](#7-hướng-dẫn-sử-dụng)
8. [Định dạng dữ liệu CSV](#8-định-dạng-dữ-liệu-csv)
9. [API](#9-api)
10. [Kiểm thử và thực nghiệm](#10-kiểm-thử-và-thực-nghiệm)
11. [Triển khai](#11-triển-khai)
12. [Bảo mật](#12-bảo-mật)
13. [Hạn chế và hướng phát triển](#13-hạn-chế-và-hướng-phát-triển)
14. [Nhóm thực hiện](#14-nhóm-thực-hiện)

## 1. Bài toán

Sinh viên có nguyện vọng, doanh nghiệp có người muốn nhận, mỗi vị trí chỉ có một số chỗ. Phân công thủ công dễ tạo ra **cặp chặn**: một sinh viên và một vị trí cùng thích nhau hơn kết quả được xếp. Khi đó hai bên có động cơ tự đổi. Một phương án không có cặp chặn gọi là **ổn định**.

Phân phòng ký túc xá và ghép bạn cùng phòng là các bài toán cùng loại: mỗi người có ưu tiên, tài nguyên có hạn.

## 2. Chức năng theo vai trò

### Sinh viên
- Xếp hạng vị trí thực tập và lưu trước hạn chót.
- Chọn, xếp hạng bạn muốn ở cùng.
- Xem kết quả được công bố và lý do không đạt nguyện vọng cao hơn (không hiện tên người khác).

### Doanh nghiệp
- Xem người đăng ký từng vị trí và xếp hạng họ.
- Người không được xếp hạng được hiểu là không chấp nhận.

### Nhà trường
- Đặt hạn chót, nhập dữ liệu từ CSV.
- Chạy và so sánh các chế độ, xem đồ thị hai phía và cặp chặn.
- Công bố kết quả, tải CSV, đặt lại kết quả.
- Phân phòng, ghép phòng đôi, kiểm tra tỷ lệ ngành.
- Xem Gale–Shapley chạy từng bước.

## 3. Các chế độ ghép cặp

| Chế độ | Mục tiêu | Ổn định |
|---|---|---|
| Ổn định, tốt nhất cho sinh viên | Mỗi sinh viên nhận vị trí tốt nhất có thể trong các nghiệm ổn định | Có |
| Ổn định, tốt nhất cho doanh nghiệp | Ưu tiên phía doanh nghiệp | Có |
| Ổn định, công bằng | Cực tiểu tổng thứ hạng của hai phía | Có |
| Ổn định, Király | Xử lý đồng hạng, xấp xỉ số cặp tối đa | Ổn định yếu |
| Nhiều cặp nhất | Ghép được nhiều sinh viên nhất | Không đảm bảo |
| Tổng lợi ích lớn nhất | Cực đại tổng mức hài lòng | Không đảm bảo |

> **Lưu ý về Király:** lõi thuật toán xử lý được đồng hạng, nhưng giao diện và tệp CSV hiện chỉ nhận thứ hạng không trùng nhau.

## 4. Thuật toán

Các thuật toán nằm trong `matchhub_core/`.

| Thuật toán | Tệp | Dùng cho | Thời gian |
|---|---|---|---|
| Gale–Shapley có chỉ tiêu | `gale_shapley.py` | Ghép cặp ổn định | O(\|E\| log q) |
| Király | `kiraly.py` | Đồng hạng phía doanh nghiệp | — |
| Hopcroft–Karp | `hopcroft_karp.py` | Nhiều cặp nhất | O(\|E\|√\|V\|) |
| Hungary | `hungarian.py` | Tổng lợi ích lớn nhất | O(n³) |
| Phép quay, Dinic | `rotations.py`, `maxflow.py` | Ghép cặp công bằng | O(n²) cho phần tìm phép quay |
| Irving, Tan | `roommates.py` | Bạn cùng phòng | O(n²) |
| Tham lam, đổi chỗ, quy hoạch nguyên | `dormitory.py` | Phân phòng | Bài toán NP-khó |
| Quy hoạch nguyên | `diversity.py` | Tỷ lệ ngành | Có giới hạn thời gian |

### Tính chất chính
- **Gale–Shapley:** dừng sau tối đa n·m lời đề nghị, kết quả ổn định và tối ưu cho phía đề nghị.
- **Không thao túng:** khi sinh viên đề nghị, khai đúng nguyện vọng là lựa chọn tốt nhất cho sinh viên.
- **Định lý bệnh viện nông thôn:** với danh sách nghiêm ngặt, mọi nghiệm ổn định ghép cùng một tập sinh viên.
- **Bạn cùng phòng:** có thể không tồn tại nghiệm ổn định, khi đó hệ thống chỉ ra chu trình lẻ làm bằng chứng.

### Kiểm chứng hình thức
`lean/GaleShapley.lean` (Lean 4.24, không dùng Mathlib) chứng minh cho Gale–Shapley **một–một**: thuật toán dừng, kết quả hợp lệ, ổn định và tối ưu cho phía đề nghị. Bản có chỉ tiêu được chứng minh trên giấy trong báo cáo.

## 5. Kiến trúc

```
web/            Giao diện React + TypeScript
  │  REST, JSON
server/         FastAPI: phân quyền, kiểm tra dữ liệu, giải thích
  │  danh sách số nguyên          ↔  SQLite / PostgreSQL
matchhub_core/  Thuật toán, không phụ thuộc web và cơ sở dữ liệu
```

| Thư mục | Nội dung |
|---|---|
| `matchhub_core/` | Thuật toán và kiểm chứng kết quả |
| `server/` | API, đăng nhập, cơ sở dữ liệu, dữ liệu mẫu |
| `web/` | Giao diện |
| `tests/` | Kiểm thử tự động |
| `experiments/` | Mã và kết quả thực nghiệm |
| `scripts/` | Kiểm thử đột biến |
| `lean/` | Chứng minh Lean 4 |
| `data/` | Tệp CSV mẫu |

## 6. Cài đặt và chạy

**Yêu cầu:** Python 3.11 trở lên, Node.js 22, Git.

```bash
git clone https://github.com/25112181/MatchHub.git
cd MatchHub
python -m venv .venv
```

Kích hoạt môi trường ảo:

```bash
source .venv/bin/activate      # macOS, Linux
.venv\Scripts\activate         # Windows
```

Cài thư viện và build giao diện:

```bash
pip install -r requirements.txt
cd web
npm ci
npm run build
cd ..
```

Đặt mật khẩu quản trị (ít nhất 12 ký tự) trước lần chạy đầu:

```bash
export MATCHHUB_ADMIN_PASSWORD="mat-khau-cua-ban"      # macOS, Linux
$env:MATCHHUB_ADMIN_PASSWORD="mat-khau-cua-ban"        # Windows PowerShell
```

Chạy:

```bash
python run.py
```

Mở http://localhost:8000. Có thể đổi cổng bằng `python run.py --port 9000`.

### Biến môi trường

| Biến | Ý nghĩa | Mặc định |
|---|---|---|
| `MATCHHUB_ADMIN_PASSWORD` | Mật khẩu `admin`, cần khi khởi tạo dữ liệu | Không có |
| `MATCHHUB_DEMO_PASSWORD` | Mật khẩu tài khoản dùng thử | `matchhub` |
| `DATABASE_URL` | Chuỗi kết nối cơ sở dữ liệu | `sqlite:///matchhub.db` |
| `PORT` | Cổng chạy | `8000` |

Để tạo lại dữ liệu mẫu khi dùng SQLite, dừng máy chủ, xóa `matchhub.db` rồi chạy lại.

## 7. Hướng dẫn sử dụng

### Tài khoản dùng thử

| Vai trò | Tên đăng nhập | Mật khẩu |
|---|---|---|
| Sinh viên | `sv001` – `sv024` | `matchhub` |
| Doanh nghiệp | `dn1` – `dn6` | `matchhub` |
| Nhà trường | `admin` | giá trị của `MATCHHUB_ADMIN_PASSWORD` |

Dữ liệu mẫu là dữ liệu giả: 24 sinh viên, 6 doanh nghiệp, 10 vị trí.

### Quy trình một đợt ghép cặp
1. Nhà trường đặt hạn chót và nhập dữ liệu.
2. Sinh viên xếp hạng vị trí.
3. Doanh nghiệp xếp hạng người đăng ký.
4. Nhà trường bấm chạy ghép cặp, so sánh các chế độ.
5. Bấm vào sinh viên để xem lý do.
6. Chọn một phương án và công bố.
7. Sinh viên, doanh nghiệp xem kết quả.

## 8. Định dạng dữ liệu CSV

Tệp mã hóa **UTF-8**, tối đa 5 MB. Toàn bộ tệp được kiểm tra trước khi ghi, có lỗi thì không ghi dòng nào.

| Tệp | Các cột |
|---|---|
| `students.csv` | `ma_sv,ho_ten,nganh,gioi_tinh` |
| `positions.csv` | `ma_vt,doanh_nghiep,ten_vi_tri,chi_tieu` |
| `student_prefs.csv` | `ma_sv,thu_tu,ma_vt` |
| `position_prefs.csv` | `ma_vt,thu_tu,ma_sv` |

Ví dụ `student_prefs.csv`:

```csv
ma_sv,thu_tu,ma_vt
SV001,1,VT10
SV001,2,VT02
```

## 9. API

| Phương thức, đường dẫn | Quyền | Chức năng |
|---|---|---|
| `POST /api/login` | Tất cả | Đăng nhập |
| `POST /api/change-password` | Đã đăng nhập | Đổi mật khẩu |
| `POST /api/change-password-before-login` | Sinh viên, doanh nghiệp | Đổi mật khẩu từ màn hình đăng nhập |
| `GET, PUT /api/student` | Sinh viên | Nguyện vọng và kết quả |
| `GET /api/company` | Doanh nghiệp | Người đăng ký |
| `PUT /api/company/positions/{id}` | Doanh nghiệp | Lưu xếp hạng |
| `GET /api/admin/overview` | Nhà trường | Tổng quan |
| `PUT /api/admin/deadline` | Nhà trường | Đặt hạn chót |
| `POST /api/admin/import/{kind}` | Nhà trường | Nhập CSV |
| `POST /api/admin/run` | Nhà trường | Chạy các chế độ |
| `GET /api/admin/explain` | Nhà trường | Giải thích kết quả |
| `POST /api/admin/publish` | Nhà trường | Công bố |
| `GET /api/admin/export` | Nhà trường | Tải CSV |
| `POST /api/admin/reset-results` | Nhà trường | Xóa kết quả, giữ dữ liệu |
| `POST /api/admin/students/{username}/reset-password` | Nhà trường | Đặt lại mật khẩu sinh viên |
| `POST /api/admin/dormitory` | Nhà trường | Phân phòng |
| `POST /api/admin/roommates` | Nhà trường | Ghép phòng đôi |
| `POST /api/admin/diversity` | Nhà trường | Tỷ lệ ngành |
| `POST /api/lab/gale-shapley`, `/api/lab/roommates` | Đã đăng nhập | Chạy trên dữ liệu tự nhập |

## 10. Kiểm thử và thực nghiệm

```bash
pip install -r requirements-dev.txt
export MATCHHUB_ADMIN_PASSWORD="mat-khau-kiem-thu"
NUMBA_DISABLE_JIT=1 pytest --cov     # macOS, Linux
mypy
cd lean && lake build
```

Trên Windows PowerShell, đặt `$env:NUMBA_DISABLE_JIT="1"` rồi chạy `pytest --cov`.

Bộ kiểm thử gồm kiểm thử đơn vị, đối chứng với vét cạn và thư viện (SciPy, NetworkX, `matching`), kiểm thử thuộc tính bằng Hypothesis và kiểm thử API. GitHub Actions chạy kiểm thử Python, build giao diện và kiểm tra Lean.

Chạy lại thực nghiệm: `python experiments/run_all.py`. Kết quả lưu ở `experiments/results/`. Thời gian chạy phụ thuộc máy.

## 11. Triển khai

`Dockerfile` build giao diện rồi đóng gói cùng máy chủ. `render.yaml` cấu hình dịch vụ web và PostgreSQL trên Render. Khi triển khai cần đặt `MATCHHUB_ADMIN_PASSWORD` trong phần biến môi trường.

## 12. Bảo mật

- Mật khẩu được băm bằng PBKDF2-SHA256.
- Phiên đăng nhập hết hạn sau 8 giờ.
- API kiểm tra quyền theo vai trò.
- Tài khoản dùng thử có mật khẩu công khai. Trước khi dùng dữ liệu thật cần thay toàn bộ mật khẩu, dùng HTTPS và có sự đồng ý của sinh viên.

## 13. Hạn chế và hướng phát triển

**Hạn chế**
- Chưa nhập được đồng hạng qua giao diện; chưa hỗ trợ đồng hạng phía sinh viên.
- Thực nghiệm dùng dữ liệu tổng hợp.
- Mỗi lần chỉ quản lý một đợt ghép cặp.

**Hướng phát triển**
- Cho doanh nghiệp xếp đồng hạng trên giao diện.
- Quản lý nhiều đợt thực tập, ghi nhật ký quản trị.
- Giới hạn số lần đăng nhập sai.
- Thử nghiệm trên dữ liệu thực tế.

## 14. Nhóm thực hiện

| Thành viên | Phần phụ trách chính | Đóng góp |
|---|---|---|
| Nguyễn Ngọc Minh Phượng (trưởng nhóm) | Phép quay, bạn cùng phòng, phân phòng, dịch vụ, Király, reset kết quả, đổi mật khẩu, giao diện điện thoại, triển khai web | 33,34% |
| Lê Phương Linh | Gale–Shapley, kiểm chứng kết quả, cổng sinh viên, Lean | 33,33% |
| Phạm Đông Phương | Hopcroft–Karp, Hungary, tỷ lệ ngành, thực nghiệm | 33,33% |

Nhóm có sử dụng công cụ AI (Claude) hỗ trợ sinh mã, chứng minh, kiểm thử và soạn thảo; chi tiết ở phụ lục báo cáo.
