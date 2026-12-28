# MATCHHUB – HỆ THỐNG HỖ TRỢ GHÉP CẶP THỰC TẬP VÀ PHÂN PHÒNG KÝ TÚC XÁ

**Nền tảng hỗ trợ ghép cặp ổn định giữa sinh viên và vị trí thực tập, đồng thời nghiên cứu các phương pháp phân bổ có xét đến nguyện vọng, thứ tự ưu tiên và chỉ tiêu.**

Dự án thuộc học phần **Toán rời rạc** – Trường Đại học Việt Nhật, Đại học Quốc gia Hà Nội.

---

## 1. Giới thiệu

MatchHub là hệ thống hỗ trợ giải quyết bài toán ghép cặp giữa sinh viên và các vị trí thực tập dựa trên danh sách nguyện vọng của sinh viên, thứ tự ưu tiên của đơn vị tuyển dụng và số lượng chỉ tiêu của từng vị trí.

Trong thực tế, việc phân bổ sinh viên vào các vị trí thực tập hoặc phòng ký túc xá cần xem xét nhiều điều kiện khác nhau. Nếu thực hiện thủ công, quá trình này có thể mất nhiều thời gian, khó kiểm soát và dễ phát sinh những kết quả không phù hợp với nguyện vọng của các bên.

Xuất phát từ vấn đề đó, nhóm xây dựng MatchHub nhằm:
- Nghiên cứu và triển khai các thuật toán ghép cặp ổn định.
- Hỗ trợ quản lý thông tin sinh viên, vị trí và nguyện vọng.
- Tự động thực hiện quá trình ghép cặp theo các tiêu chí đã thiết lập.
- Kiểm tra tính ổn định của kết quả thông qua việc xác định các cặp chặn.
- Cung cấp giao diện trực quan để quản lý và theo dõi kết quả.

Hệ thống tập trung vào việc kết hợp cơ sở lý thuyết của bài toán ghép cặp với khả năng ứng dụng trong một sản phẩm phần mềm thực tế.

## 2. Các chức năng chính

| Phân hệ | Chức năng |
|---|---|
| Sinh viên | Đăng nhập, xem thông tin, quản lý và sắp xếp nguyện vọng, theo dõi kết quả ghép cặp. |
| Đơn vị tuyển dụng | Quản lý thông tin vị trí, chỉ tiêu và thứ tự ưu tiên sinh viên. |
| Quản trị viên | Quản lý tài khoản, dữ liệu, vị trí, chỉ tiêu và quá trình ghép cặp. |
| Ghép cặp | Thực hiện ghép cặp bằng các thuật toán được triển khai trong hệ thống. |
| Kiểm tra kết quả | Xác định cặp chặn và đánh giá tính ổn định của kết quả ghép cặp. |

### Một số chức năng bổ sung

- Hỗ trợ thứ hạng ngang nhau ở phía doanh nghiệp trong phạm vi thuật toán Király được triển khai.
- Chức năng đặt lại kết quả ghép cặp (Reset).
- Chức năng đổi mật khẩu.
- Giao diện có khả năng hiển thị trên máy tính và thiết bị di động.

## 3. Các thuật toán được nghiên cứu và triển khai

Dự án tập trung nghiên cứu ba thuật toán chính:

### 3.1. Gale–Shapley

Thuật toán Gale–Shapley giải quyết bài toán ghép cặp ổn định thông qua cơ chế đề xuất và từ chối.

Các bên tham gia lần lượt đưa ra đề xuất theo thứ tự ưu tiên. Kết quả cuối cùng là một phương án ghép cặp ổn định theo điều kiện của bài toán.

### 3.2. Irving

Thuật toán Irving được nghiên cứu và triển khai cho bài toán ghép cặp ổn định một-một.

Thuật toán sử dụng các giai đoạn xử lý để loại bỏ những lựa chọn không còn phù hợp, từ đó xác định khả năng tồn tại của phương án ghép cặp ổn định.

### 3.3. Király

Király được sử dụng để nghiên cứu bài toán ghép cặp có chỉ tiêu, trong đó một vị trí có thể tiếp nhận nhiều sinh viên.

Dự án mở rộng kiểm thử với trường hợp doanh nghiệp có thể xếp hạng ngang nhau. Kết quả được đánh giá thông qua việc kiểm tra các cặp chặn và tính ổn định của phương án ghép cặp.

**Lưu ý:** Phạm vi xử lý thứ hạng ngang nhau hiện tập trung ở phía doanh nghiệp; hệ thống chưa triển khai đầy đủ trường hợp ngang hạng ở cả hai phía.

## 4. Quy trình sử dụng hệ thống

Quy trình tổng quát gồm các bước:

1. Quản trị viên chuẩn bị dữ liệu sinh viên và các vị trí thực tập.
2. Đơn vị tuyển dụng thiết lập thông tin vị trí, chỉ tiêu và thứ tự ưu tiên.
3. Sinh viên đăng nhập và gửi danh sách nguyện vọng.
4. Quản trị viên lựa chọn thuật toán phù hợp để thực hiện ghép cặp.
5. Hệ thống xử lý dữ liệu và tạo kết quả ghép cặp.
6. Kết quả được kiểm tra thông qua việc xác định các cặp chặn.
7. Người dùng theo dõi kết quả trên giao diện hệ thống.

Quy trình này giúp quá trình phân bổ được thực hiện có hệ thống, hạn chế thao tác thủ công và hỗ trợ đánh giá chất lượng kết quả.

## 5. Công nghệ sử dụng

| Thành phần | Công nghệ |
|---|---|
| Backend | Python, FastAPI |
| Frontend | Giao diện web |
| Kiểm thử | Pytest |
| Quản lý mã nguồn | Git, GitHub |
| Triển khai | Docker, Render |

Các công nghệ trên được sử dụng để xây dựng API, xử lý dữ liệu, triển khai thuật toán và cung cấp giao diện tương tác cho người dùng.

## 6. Cài đặt và chạy dự án

### 6.1. Yêu cầu môi trường

- Python.
- Git.
- Node.js và npm nếu cần chạy riêng giao diện web.
- Trình duyệt web hiện đại.

### 6.2. Tải mã nguồn

```bash
git clone https://github.com/25112181/MatchHub.git
cd MatchHub
```

### 6.3. Cài đặt môi trường Python

```bash
python -m venv .venv
```

Kích hoạt môi trường ảo:

**Windows:**

```bash
.venv\Scripts\activate
```

**macOS/Linux:**

```bash
source .venv/bin/activate
```

Cài đặt các thư viện:

```bash
pip install -r requirements.txt
```

### 6.4. Chạy hệ thống

Dự án sử dụng FastAPI cho phần xử lý phía máy chủ. Các biến môi trường và cấu hình cơ sở dữ liệu cần được thiết lập theo cấu hình triển khai của repository.

Đối với môi trường phát triển, thực hiện theo cấu hình chạy Backend và Frontend được cung cấp trong mã nguồn.

## 7. Kiểm thử và đánh giá

Dự án sử dụng Pytest để kiểm tra các chức năng và thuật toán.

Chạy toàn bộ kiểm thử:

```bash
python -m pytest -v
```

Chạy riêng kiểm thử thuật toán Király:

```bash
python -m pytest tests/test_kiraly.py -v
```

Các nội dung kiểm thử tập trung vào:

- Kiểm tra tính đúng đắn của kết quả ghép cặp.
- Kiểm tra các trường hợp có chỉ tiêu tại từng vị trí.
- Kiểm tra trường hợp doanh nghiệp có thứ hạng ngang nhau.
- Xác định và kiểm tra các cặp chặn.
- Kiểm tra chức năng Reset và đổi mật khẩu.
- Kiểm tra khả năng hiển thị trên các kích thước màn hình khác nhau.

Kết quả kiểm thử được sử dụng để phát hiện lỗi, đánh giá tính đúng đắn và cải thiện hệ thống trong quá trình phát triển.

## 8. Triển khai hệ thống

Dự án được cấu hình triển khai bằng Docker và Render.

Quy trình triển khai tổng quát:

1. Đẩy mã nguồn lên GitHub.
2. Kết nối repository với dịch vụ Render.
3. Thiết lập các biến môi trường cần thiết.
4. Tiến hành triển khai Backend.
5. Kiểm tra trạng thái hoạt động của API.
6. Truy cập giao diện web và kiểm tra các chức năng chính.

**Repository:**  
https://github.com/25112181/MatchHub

**Website demo:**  
[Điền đường dẫn website đã triển khai]

## 9. Hạn chế và hướng phát triển

Mặc dù đã triển khai các chức năng chính, hệ thống vẫn còn một số hạn chế:

- Chưa hỗ trợ đầy đủ thứ hạng ngang nhau ở cả hai phía.
- Phạm vi thử nghiệm và dữ liệu thực tế còn hạn chế.
- Cần tiếp tục cải thiện hiệu suất khi xử lý dữ liệu có quy mô lớn.
- Cần tăng cường các cơ chế bảo mật và quản lý hoạt động của hệ thống.

Trong tương lai, nhóm định hướng:
- Mở rộng các trường hợp ghép cặp có thứ hạng ngang nhau.
- Cải thiện hiệu quả xử lý của các thuật toán.
- Bổ sung chức năng thống kê và theo dõi kết quả.
- Tăng cường bảo mật và hoàn thiện giao diện.
- Đánh giá hệ thống với dữ liệu thực tế có quy mô lớn hơn.

## 10. Cấu trúc mã nguồn

| Thành phần | Nội dung |
|---|---|
| `server/` | Xử lý Backend, API và các chức năng phía máy chủ. |
| `web/` | Giao diện người dùng của hệ thống. |
| `tests/` | Các tệp kiểm thử tự động. |
| `requirements.txt` | Danh sách thư viện Python cần thiết. |
| `Dockerfile` | Cấu hình xây dựng và triển khai ứng dụng. |
| `render.yaml` | Cấu hình triển khai dịch vụ trên Render. |

## 11. Thông tin dự án

- **Tên dự án:** MatchHub.
- **Học phần:** Toán rời rạc.
- **Đơn vị:** Trường Đại học Việt Nhật – Đại học Quốc gia Hà Nội.
- **Năm thực hiện:** 2026.

---
**MatchHub – Hỗ trợ ghép cặp ổn định và phân bổ vị trí.**
