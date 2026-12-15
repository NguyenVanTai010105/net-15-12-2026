# RELEASE NOTE — BÀI CUỐI KỲ KIỂM THỬ PHẦN MỀM (KTPM)

## 1. Thông tin chung

- **Đề tài:** Kiểm thử tự động (Automation Testing) chức năng **Đăng nhập & Đăng ký** trên hệ thống **Viblo** (`https://viblo.asia/`).
- **Công cụ & Công nghệ:** Python 3.10+, Selenium WebDriver 4+, `unittest`, Data-Driven Testing (JSON), Page Object Model (POM).
- **Phiên bản bàn giao:** `v1.0.0`
- **Cấu trúc gói nộp bài (`.zip`):**
  ```text
  NhomXX_KTPM_AutomationTest/
  ├── test.py                 # (1) Test script chính (POM + unittest + Data-Driven)
  ├── requirements.txt        # (1) Danh sách thư viện cần cài đặt
  ├── data/
  │   └── test_data.json      # (2) Bộ dữ liệu kiểm thử (Data Test)
  ├── RELEASE_NOTE.md         # (3) Release Note: % đóng góp thành viên & hướng dẫn chạy
  └── FLOW.md                 # Tài liệu mô tả luồng kiểm thử & sơ đồ kiến trúc
  ```

---

## 2. Bảng tỷ lệ % đóng góp của các thành viên

> **Lưu ý cho nhóm:** Điền đầy đủ thông tin thành viên, MSSV, công việc phụ trách và chỉnh lại % sao cho **Tổng = 100%** trước khi nén file `.zip` nộp bài.

| STT | Họ và tên | MSSV | Công việc phụ trách | % Đóng góp |
| :-: | :--- | :--- | :--- | :-: |
| 1 | *(Điền họ tên thành viên 1)* | *(MSSV)* | Thiết kế kiến trúc script Selenium (POM), viết test Đăng nhập | 35% |
| 2 | *(Điền họ tên thành viên 2)* | *(MSSV)* | Thiết kế bộ Data Test (`test_data.json`), viết test Đăng ký | 35% |
| 3 | *(Điền họ tên thành viên 3)* | *(MSSV)* | Viết tài liệu luồng (`FLOW.md`), `RELEASE_NOTE.md`, chạy nghiệm thu & đóng gói | 30% |
| **Tổng** | | | | **100%** |

---

## 3. Nội dung phát hành (Release Highlights)

- **Tự động hóa đầy đủ 6 kịch bản kiểm thử (TC01 – TC06):**
  - **Nhóm Đăng nhập (3 TC):** Thiếu mật khẩu (`TC01`), thiếu tên đăng nhập/email (`TC02`), sai tài khoản hoặc mật khẩu (`TC03`).
  - **Nhóm Đăng ký (3 TC):** Bỏ trống cả 5 trường (`TC04`), email sai định dạng (`TC05`), mật khẩu không hợp lệ chứa khoảng trắng (`TC06`).
- **Tách riêng Data Test (`data/test_data.json`):** Cho phép thêm/chỉnh sửa dữ liệu đầu vào và thông báo kỳ vọng mà không cần sửa mã nguồn `test.py`.
- **Tối ưu độ ổn định & tốc độ:**
  - Dùng **Explicit Wait (`WebDriverWait`)** thay cho `time.sleep()` cứng.
  - Độc lập hóa các test case bằng `reset_form()` trước mỗi case.
  - Sử dụng **Selenium Manager** tích hợp trong Selenium 4 (tự tải đúng phiên bản ChromeDriver theo trình duyệt Chrome trên máy).

---

## 4. Hướng dẫn cài đặt & chạy Test Script

### Bước 1: Yêu cầu môi trường
- **Python:** phiên bản `3.10` trở lên (kiểm tra bằng lệnh `python --version`).
- **Trình duyệt:** Google Chrome bản mới nhất và có kết nối Internet để truy cập `https://viblo.asia/`.

### Bước 2: Giải nén & cài đặt thư viện
Mở Terminal / PowerShell tại thư mục gốc sau khi giải nén file `.zip`, sau đó cài đặt thư viện:

```bash
pip install -r requirements.txt
```

### Bước 3: Chạy bộ kiểm thử tự động
Chạy trực tiếp bằng một trong hai lệnh sau:

```bash
python test.py
```

Hoặc chạy qua module `unittest`:

```bash
python -m unittest -v test.py
```

### Bước 4: Đọc kết quả kiểm thử
Khi chạy với `verbosity=2` (mặc định trong `test.py`), màn hình terminal sẽ in chi tiết từng test case được nạp từ `data/test_data.json`:
- `ok`: Test case **PASS** (hệ thống hiển thị đầy đủ thông báo lỗi mong đợi).
- `FAIL`: Test case **FAIL** và in rõ danh sách thông báo mong đợi chưa xuất hiện trên giao diện.

### Tùy chỉnh nhanh (nếu cần)
- **Giữ trình duyệt mở sau khi chạy xong:** Mở `test.py`, đổi `KEEP_BROWSER_OPEN = True` trong lớp `Config`.
- **Thêm hoặc sửa dữ liệu kiểm thử:** Chỉnh sửa trực tiếp trong [data/test_data.json](./data/test_data.json) theo đúng cấu trúc JSON sẵn có, sau đó chạy lại `python test.py`.

---

## 5. Hướng dẫn đóng gói file `.zip` để nộp bài

Sau khi nhóm đã điền xong bảng **% đóng góp thành viên** ở Mục 2, chạy lệnh PowerShell sau ngay tại thư mục chứa bài (nhớ bỏ qua thư mục `__pycache__` nếu có):

```powershell
Compress-Archive -Path test.py, requirements.txt, data, RELEASE_NOTE.md, FLOW.md -DestinationPath NhomXX_KTPM_AutomationTest.zip -Force
```
