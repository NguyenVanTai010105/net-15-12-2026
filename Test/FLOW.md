# Tài liệu Luồng Kiểm Thử Tự Động — Viblo Auth (Data-Driven)

Tài liệu này mô tả kiến trúc, luồng nạp dữ liệu từ **Data Test** ([data/test_data.json](./data/test_data.json)), luồng thực thi của [test.py](./test.py) và chi tiết 6 kịch bản kiểm thử chức năng Đăng nhập & Đăng ký trên Viblo.

---

## 1. Kiến trúc tổng quan

Dự án áp dụng **Data-Driven Testing** kết hợp **Page Object Model (POM) nhẹ** và framework **`unittest`**, chia thành 5 tầng tách biệt:

| Thành phần | File / Lớp | Vai trò |
| :--- | :--- | :--- |
| **Dữ liệu kiểm thử (Data Test)** | `data/test_data.json` | Lưu toàn bộ kịch bản kiểm thử (mã TC, nhóm chức năng, hành động, dữ liệu đầu vào, danh sách thông báo kỳ vọng). |
| **Cấu hình & Bộ định vị** | `Config`, `Locators` (`test.py`) | Tập trung đường dẫn `DATA_FILE`, URL, thời gian chờ (timeout) và các Locator giao diện. |
| **Bộ nạp dữ liệu** | `load_test_cases()`, `_register_data_driven_tests()` | Đọc & kiểm tra tính hợp lệ của JSON, sau đó tự động sinh từng hàm `test_XX_<id>_<slug>` gắn vào `TestVibloAuth`. |
| **Thao tác trang (POM)** | `BasePage`, `LoginPage`, `RegisterPage` | Đóng gói Explicit Wait (`WebDriverWait`), nhập liệu an toàn cho Vue/Element UI (`clear_and_type`), kiểm tra thông báo hiển thị (`wait_for_messages`) và các hành động nghiệp vụ trên trang. |
| **Bộ thực thi kiểm thử** | `TestVibloAuth` (`unittest.TestCase`) | Quản lý vòng đời Chrome (`setUpClass`/`tearDownClass`) và điều phối thực thi từng test case qua `execute_case()`. |

---

## 2. Sơ đồ luồng thực thi tổng thể

```mermaid
flowchart TD
    Data[("data/test_data.json<br/>(6 test cases)")] --> Loader["load_test_cases() &<br/>_register_data_driven_tests()"]
    Loader --> Start(["Bắt đầu chạy python test.py"])
    Start --> Setup["setUpClass: Khởi tạo ChromeDriver & maximize"]
    Setup --> Home["Mở https://viblo.asia/ -> click .login-button"]
    Home --> WaitLogin["Chờ đủ 2 ô input trên trang Đăng nhập"]

    WaitLogin --> Loop{"Lần lượt chạy từng<br/>test_XX được sinh từ JSON"}
    Loop --> CheckGroup{"group == 'login'<br/>hay 'register'?"}

    CheckGroup -- "login (TC01–TC03)" --> ResetLogin["login_page.reset_form()"]
    ResetLogin --> ActLogin["submit_login(**inputs)"]
    ActLogin --> Verify

    CheckGroup -- "register (TC04–TC06)" --> EnsureReg["Nếu chưa ở trang Register:<br/>login_page.navigate_to_register()"]
    EnsureReg --> ResetReg["register_page.reset_form()"]
    ResetReg --> ActReg{"action là gì?"}
    ActReg -- submit_register --> DoSubReg["submit_register(**inputs)"] --> Verify
    ActReg -- input_email_only --> DoEmail["input_email_only(**inputs) + TAB"] --> Verify

    Verify["wait_for_messages(expected_messages)"] --> Assert{"Đủ tất cả thông báo<br/>trong body.text?"}
    Assert -- Có --> Pass["PASS (ok)"] --> NextCase{"Còn test case?"}
    Assert -- Không --> Fail["FAIL (in rõ thông báo thiếu)"] --> NextCase

    NextCase -- Có --> Loop
    NextCase -- Không --> TearDown["tearDownClass: Đóng trình duyệt (driver.quit)"]
    TearDown --> Report(["In báo cáo kết quả unittest"])
```

---

## 3. Sơ đồ tuần tự bên trong một Test Case

Mỗi test case được chạy độc lập theo chu trình 5 bước (**Load → Isolate → Act → Wait → Assert**):

```mermaid
sequenceDiagram
    participant Data as data/test_data.json
    participant Suite as TestVibloAuth
    participant Page as LoginPage / RegisterPage
    participant Base as BasePage (Explicit Wait)
    participant Browser as Chrome (Viblo Web)

    Data-->>Suite: 1. Cung cấp dict `case` (group, action, inputs, expected_messages)
    Suite->>Page: 2. reset_form() (chuyển trang nếu đổi nhóm)
    Page->>Browser: Tải lại trang / mở đúng URL
    Page->>Base: wait_all_inputs(2 hoặc 5)
    Base-->>Page: Trả về danh sách ô input đã sẵn sàng

    Suite->>Page: 3. Gọi action (submit_login / submit_register / input_email_only)
    Page->>Base: clear_and_type(Ctrl+A, Backspace, nhập dữ liệu)
    Base->>Browser: Nhập liệu chuẩn cho Vue v-model
    Page->>Base: wait_clickable(nút Submit) & click()
    Base->>Browser: Gửi form / kích hoạt validation

    Suite->>Base: 4. wait_for_messages(expected_messages)
    loop Chờ tối đa MESSAGE_TIMEOUT giây
        Base->>Browser: Đọc văn bản hiển thị (body.text)
    end
    Base-->>Suite: Trả về (passed, missing_messages)

    Suite->>Suite: 5. assertTrue(passed) & báo chi tiết nếu thiếu
```

---

## 4. Chi tiết bộ Data Test (`data/test_data.json`)

### Nhóm 1: Kiểm thử Đăng nhập (`group: "login"`)

| Mã TC | Tên hàm sinh tự động | Action | Dữ liệu đầu vào (`inputs`) | Thông báo kỳ vọng (`expected_messages`) |
| :--- | :--- | :--- | :--- | :--- |
| **TC01** | `test_01_TC01_login_missing_password` | `submit_login` | `username = "havanhau"`, `password = ""` | `Mật khẩu là bắt buộc` |
| **TC02** | `test_02_TC02_login_missing_username` | `submit_login` | `username = ""`, `password = "HaVanHau@@"` | `Tên người dùng/email là bắt buộc` |
| **TC03** | `test_03_TC03_login_wrong_credentials` | `submit_login` | `username = "hau23062003@gmail.com"`, `password = "Xinhzai1102@"` | `Wrong username/email or password` |

### Nhóm 2: Kiểm thử Đăng ký (`group: "register"`)

| Mã TC | Tên hàm sinh tự động | Action | Dữ liệu đầu vào (`inputs`) | Thông báo kỳ vọng (`expected_messages`) |
| :--- | :--- | :--- | :--- | :--- |
| **TC04** | `test_04_TC04_register_empty_all_fields` | `submit_register` | Cả 5 trường đều rỗng | `Tên là bắt buộc`, `Email là bắt buộc`, `Tên tài khoản là bắt buộc`, `Mật khẩu là bắt buộc`, `Xác nhận mật khẩu là bắt buộc` |
| **TC05** | `test_05_TC05_register_invalid_email_format` | `input_email_only` | `email = "hauhauhau"` (kèm phím `TAB`) | `Phải là một email hợp lệ` |
| **TC06** | `test_06_TC06_register_invalid_password` | `submit_register` | `full_name = "Hà Văn Hậu"`, `email = "hauroll2306@gmail.com"`, `account_name = "Hau@@1212"`, `password = "hau      "`, `confirm_password = "hau      "` | `Mật khẩu không hợp lệ` |

---

## 5. Cách mở rộng thêm Test Case mới

Nhờ kiến trúc **Data-Driven**, bạn chỉ cần thêm một đối tượng mới vào mảng `"test_cases"` trong [data/test_data.json](./data/test_data.json) mà **không cần sửa file `test.py`**, ví dụ:

```json
{
  "id": "TC07",
  "slug": "register_password_mismatch",
  "group": "register",
  "action": "submit_register",
  "description": "Mật khẩu xác nhận không khớp -> báo lỗi",
  "inputs": {
    "full_name": "Nguyen Van A",
    "email": "test@example.com",
    "account_name": "nguyenvana123",
    "password": "Password@123",
    "confirm_password": "Password@456"
  },
  "expected_messages": [
    "Xác nhận mật khẩu không khớp"
  ]
}
```

Khi chạy lại `python test.py`, chương trình sẽ tự động nhận diện và thực thi thêm `TC07`.
