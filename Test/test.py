"""
Bộ kiểm thử tự động (Automation Test - Data-Driven) cho chức năng Đăng nhập & Đăng ký trên Viblo.

Kiến trúc & điểm tối ưu chính:
1. Data-Driven Testing: Tách toàn bộ dữ liệu kiểm thử (input, thông báo mong đợi)
   sang file `data/test_data.json`. Khi muốn thêm/sửa test case, chỉ cần sửa JSON,
   không cần đụng vào code Python.
2. Page Object Model (POM) nhẹ: Tách rõ Cấu hình/Locator, lớp nền `BasePage`,
   hai lớp trang (`LoginPage`, `RegisterPage`) và bộ kiểm thử (`TestVibloAuth`).
3. Explicit Wait (`WebDriverWait`): Thay hoàn toàn `time.sleep(5)` cứng giúp chạy
   nhanh, ổn định và không phụ thuộc vào tốc độ mạng cố định.
4. Selenium Manager (Selenium 4+): Tự quản lý ChromeDriver, không cần cài `webdriver-manager`.
5. `unittest` chuẩn Python: Tự động sinh từng test method từ JSON, chạy độc lập từng case
   (reset form trước mỗi case), báo cáo rõ Pass/Fail và đóng trình duyệt an toàn ở `tearDownClass`.
"""

import json
import unittest
from pathlib import Path
from typing import Any, Dict, Iterable, List, Tuple

from selenium import webdriver
from selenium.common.exceptions import TimeoutException
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.remote.webdriver import WebDriver
from selenium.webdriver.remote.webelement import WebElement
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait


# ==============================================================================
# 1. CẤU HÌNH CHUNG & DANH SÁCH LOCATOR
# ==============================================================================
class Config:
    """Chứa đường dẫn dữ liệu, URL, thời gian chờ và tùy chọn trình duyệt."""

    # Đường dẫn tương đối tới file Data Test (hoạt động độc lập với thư mục chạy lệnh)
    BASE_DIR = Path(__file__).resolve().parent
    DATA_FILE = BASE_DIR / "data" / "test_data.json"

    HOME_URL = "https://viblo.asia/"
    LOGIN_URL = "https://accounts.viblo.asia/login"
    REGISTER_URL = "https://accounts.viblo.asia/register"

    DEFAULT_TIMEOUT = 10  # Thời gian chờ tối đa (giây) cho phần tử trên giao diện
    MESSAGE_TIMEOUT = 8   # Thời gian chờ tối đa (giây) cho thông báo lỗi xuất hiện

    # Đặt True nếu muốn giữ cửa sổ Chrome mở sau khi chạy xong để quan sát
    KEEP_BROWSER_OPEN = False


class Locators:
    """Tập hợp toàn bộ bộ định vị phần tử (Locator) dùng chung."""

    # Trang chủ Viblo
    HOME_LOGIN_BUTTON = (By.CLASS_NAME, "login-button")

    # Form chung của Element UI (áp dụng cho cả trang Đăng nhập & Đăng ký)
    FORM_INPUTS = (By.CLASS_NAME, "el-input__inner")
    PAGE_BODY = (By.TAG_NAME, "body")

    # Trang Đăng nhập (accounts.viblo.asia/login)
    LOGIN_SUBMIT_BUTTON = (
        By.XPATH,
        "//button[contains(@class, 'el-button--primary') and contains(@class, 'w-100')]",
    )
    REGISTER_LINK = (By.CSS_SELECTOR, "a[href*='register']")

    # Trang Đăng ký (accounts.viblo.asia/register)
    REGISTER_SUBMIT_BUTTON = (
        By.XPATH,
        "//button[contains(@class, 'el-button--primary') and contains(@class, 'w-100')]",
    )


# ==============================================================================
# 2. HÀM ĐỌC DỮ LIỆU KIỂM THỬ (DATA LOADER)
# ==============================================================================
def load_test_cases(data_path: Path = Config.DATA_FILE) -> List[Dict[str, Any]]:
    """
    Đọc danh sách kịch bản kiểm thử từ file JSON (`data/test_data.json`).
    Kiểm tra sự tồn tại của file và các trường bắt buộc để báo lỗi rõ ràng nếu thiếu.
    """
    if not data_path.exists():
        raise FileNotFoundError(f"Không tìm thấy file dữ liệu kiểm thử: {data_path}")

    with data_path.open("r", encoding="utf-8") as file:
        payload = json.load(file)

    test_cases = payload.get("test_cases", [])
    if not isinstance(test_cases, list) or not test_cases:
        raise ValueError(f"File '{data_path}' không chứa danh sách 'test_cases' hợp lệ.")

    required_keys = {"id", "slug", "group", "action", "inputs", "expected_messages"}
    for idx, case in enumerate(test_cases, start=1):
        missing_keys = required_keys - set(case.keys())
        if missing_keys:
            raise ValueError(
                f"Test case thứ {idx} trong '{data_path}' bị thiếu trường: {sorted(missing_keys)}"
            )

    return test_cases


# ==============================================================================
# 3. LỚP CƠ SỞ (BASE PAGE) - Đóng gói các thao tác Selenium dùng chung
# ==============================================================================
class BasePage:
    """Lớp cha cung cấp các hàm chờ đợi, click, nhập liệu và xác minh thông báo lỗi."""

    def __init__(self, driver: WebDriver, timeout: int = Config.DEFAULT_TIMEOUT) -> None:
        self.driver = driver
        self.timeout = timeout

    def wait_clickable(self, locator: Tuple[str, str], timeout: int | None = None) -> WebElement:
        """Chờ cho đến khi phần tử xuất hiện và có thể click được."""
        wait_time = timeout or self.timeout
        return WebDriverWait(self.driver, wait_time).until(
            EC.element_to_be_clickable(locator)
        )

    def wait_all_inputs(self, min_count: int, timeout: int | None = None) -> List[WebElement]:
        """
        Chờ cho đến khi trang có tối thiểu `min_count` ô input Element UI.
        Giúp tránh lỗi `IndexError` khi giao diện chưa render xong.
        """
        wait_time = timeout or self.timeout

        def _has_enough_inputs(drv: WebDriver):
            elements = drv.find_elements(*Locators.FORM_INPUTS)
            return elements if len(elements) >= min_count else False

        return WebDriverWait(self.driver, wait_time).until(_has_enough_inputs)

    @staticmethod
    def clear_and_type(element: WebElement, value: str) -> None:
        """
        Xóa sạch giá trị cũ và nhập giá trị mới vào ô input.
        Sử dụng Ctrl+A + Backspace để đảm bảo tương thích với `v-model` của Vue.js / Element UI.
        """
        element.click()
        element.send_keys(Keys.CONTROL, "a")
        element.send_keys(Keys.BACKSPACE)
        if value:
            element.send_keys(value)

    def wait_for_messages(
        self,
        expected_messages: Iterable[str],
        timeout: int = Config.MESSAGE_TIMEOUT,
    ) -> Tuple[bool, List[str]]:
        """
        Chờ cho đến khi TẤT CẢ thông báo mong đợi cùng xuất hiện trên văn bản hiển thị (`body.text`).

        Trả về:
            - (True, []): nếu mọi thông báo đều hiển thị.
            - (False, missing_list): nếu hết thời gian chờ mà vẫn thiếu thông báo.
        """
        expected_list = list(expected_messages)

        def _all_present(drv: WebDriver) -> bool:
            visible_text = drv.find_element(*Locators.PAGE_BODY).text
            return all(msg in visible_text for msg in expected_list)

        try:
            WebDriverWait(self.driver, timeout).until(_all_present)
            return True, []
        except TimeoutException:
            visible_text = self.driver.find_element(*Locators.PAGE_BODY).text
            missing = [msg for msg in expected_list if msg not in visible_text]
            return False, missing


# ==============================================================================
# 4. PAGE OBJECTS - Đại diện cho từng trang chức năng
# ==============================================================================
class LoginPage(BasePage):
    """Đóng gói toàn bộ thao tác trên trang Đăng nhập của Viblo."""

    EXPECTED_INPUT_COUNT = 2  # [0] Username/Email, [1] Password

    def open_from_home(self) -> None:
        """Mở trang chủ Viblo và bấm nút Đăng nhập để vào màn hình Login."""
        self.driver.get(Config.HOME_URL)
        self.wait_clickable(Locators.HOME_LOGIN_BUTTON).click()
        self.wait_all_inputs(self.EXPECTED_INPUT_COUNT)

    def reset_form(self) -> None:
        """Đưa trang Đăng nhập về trạng thái sạch trước khi chạy một test case mới."""
        if "login" not in self.driver.current_url:
            self.driver.get(Config.LOGIN_URL)
        else:
            self.driver.refresh()
        self.wait_all_inputs(self.EXPECTED_INPUT_COUNT)

    def submit_login(self, username: str = "", password: str = "") -> None:
        """Điền thông tin tài khoản/mật khẩu và nhấn nút Đăng nhập."""
        inputs = self.wait_all_inputs(self.EXPECTED_INPUT_COUNT)
        self.clear_and_type(inputs[0], username)
        self.clear_and_type(inputs[1], password)
        self.wait_clickable(Locators.LOGIN_SUBMIT_BUTTON).click()

    def navigate_to_register(self) -> None:
        """Chuyển từ trang Đăng nhập sang trang Đăng ký."""
        try:
            self.wait_clickable(Locators.REGISTER_LINK, timeout=5).click()
        except TimeoutException:
            # Dự phòng: điều hướng trực tiếp tới URL đăng ký nếu không tìm thấy liên kết
            self.driver.get(Config.REGISTER_URL)


class RegisterPage(BasePage):
    """Đóng gói toàn bộ thao tác trên trang Đăng ký của Viblo."""

    # [0] Tên, [1] Email, [2] Tên tài khoản, [3] Mật khẩu, [4] Xác nhận mật khẩu
    EXPECTED_INPUT_COUNT = 5

    def reset_form(self) -> None:
        """Đảm bảo đang ở trang Đăng ký với trạng thái form sạch sẽ."""
        if "register" not in self.driver.current_url:
            self.driver.get(Config.REGISTER_URL)
        else:
            self.driver.refresh()
        self.wait_all_inputs(self.EXPECTED_INPUT_COUNT)

    def fill_form(
        self,
        full_name: str = "",
        email: str = "",
        account_name: str = "",
        password: str = "",
        confirm_password: str = "",
    ) -> List[WebElement]:
        """Điền đồng loạt 5 trường thông tin trên form Đăng ký."""
        inputs = self.wait_all_inputs(self.EXPECTED_INPUT_COUNT)
        values = [full_name, email, account_name, password, confirm_password]

        for field, value in zip(inputs, values):
            self.clear_and_type(field, value)

        return inputs

    def submit_register(
        self,
        full_name: str = "",
        email: str = "",
        account_name: str = "",
        password: str = "",
        confirm_password: str = "",
    ) -> None:
        """Điền thông tin đăng ký và bấm nút Tạo tài khoản."""
        self.fill_form(full_name, email, account_name, password, confirm_password)
        self.wait_clickable(Locators.REGISTER_SUBMIT_BUTTON).click()

    def input_email_only(self, email: str = "") -> None:
        """Nhập riêng trường Email rồi nhấn TAB để kích hoạt kiểm tra định dạng (blur)."""
        inputs = self.wait_all_inputs(self.EXPECTED_INPUT_COUNT)
        email_input = inputs[1]
        self.clear_and_type(email_input, email)
        email_input.send_keys(Keys.TAB)


# ==============================================================================
# 5. BỘ KIỂM THỬ DATA-DRIVEN (TEST SUITE)
# ==============================================================================
class TestVibloAuth(unittest.TestCase):
    """
    Chạy tự động toàn bộ kịch bản kiểm thử được khai báo trong `data/test_data.json`.
    Mỗi phần tử trong JSON sẽ được gắn thành một hàm `test_XX_...` độc lập trong lớp này.
    """

    driver: WebDriver
    login_page: LoginPage
    register_page: RegisterPage

    @classmethod
    def setUpClass(cls) -> None:
        """Khởi tạo ChromeDriver 1 lần duy nhất và mở từ trang chủ Viblo -> trang Đăng nhập."""
        options = Options()
        if Config.KEEP_BROWSER_OPEN:
            options.add_experimental_option("detach", True)

        cls.driver = webdriver.Chrome(options=options)
        cls.driver.maximize_window()

        cls.login_page = LoginPage(cls.driver)
        cls.register_page = RegisterPage(cls.driver)

        cls.login_page.open_from_home()

    @classmethod
    def tearDownClass(cls) -> None:
        """Đóng trình duyệt sạch sẽ sau khi hoàn tất toàn bộ bộ kiểm thử."""
        if not Config.KEEP_BROWSER_OPEN and getattr(cls, "driver", None):
            cls.driver.quit()

    def execute_case(self, case: Dict[str, Any]) -> None:
        """
        Thực thi một test case bất kỳ dựa trên metadata đọc từ `data/test_data.json`:
        1. Điều hướng & làm sạch form theo `group` (`login` hoặc `register`).
        2. Gọi hành động tương ứng theo `action` kèm dữ liệu `inputs`.
        3. Chờ và xác minh toàn bộ thông báo lỗi trong `expected_messages`.
        """
        group = case["group"]
        action = case["action"]
        inputs = case["inputs"]
        expected_messages = case["expected_messages"]

        if group == "login":
            page: BasePage = self.login_page
            self.login_page.reset_form()

            if action == "submit_login":
                self.login_page.submit_login(**inputs)
            else:
                self.fail(f"[{case['id']}] Không hỗ trợ action '{action}' cho nhóm 'login'.")

        elif group == "register":
            page = self.register_page
            # Nếu đang ở trang đăng nhập thì click chuyển sang trang đăng ký
            if "register" not in self.driver.current_url:
                self.login_page.navigate_to_register()
            self.register_page.reset_form()

            if action == "submit_register":
                self.register_page.submit_register(**inputs)
            elif action == "input_email_only":
                self.register_page.input_email_only(**inputs)
            else:
                self.fail(f"[{case['id']}] Không hỗ trợ action '{action}' cho nhóm 'register'.")
        else:
            self.fail(f"[{case['id']}] Nhóm kiểm thử không hợp lệ: '{group}'.")

        passed, missing = page.wait_for_messages(expected_messages)
        self.assertTrue(
            passed,
            msg=f"[{case['id']}] Không tìm thấy thông báo mong đợi trên trang: {missing}",
        )


def _register_data_driven_tests() -> None:
    """
    Đọc `data/test_data.json` và tự động tạo hàm `test_XX_<id>_<slug>` gắn vào `TestVibloAuth`.
    Cách này giúp `unittest` hiển thị từng test case thành một dòng riêng biệt (ok / FAIL)
    và chạy đúng thứ tự khai báo trong file JSON.
    """
    for index, case in enumerate(load_test_cases(), start=1):
        method_name = f"test_{index:02d}_{case['id']}_{case['slug']}"

        def _make_test(case_data: Dict[str, Any]):
            def _test_method(self: TestVibloAuth) -> None:
                self.execute_case(case_data)

            _test_method.__name__ = method_name
            _test_method.__doc__ = f"{case_data['id']}: {case_data.get('description', '')}"
            return _test_method

        setattr(TestVibloAuth, method_name, _make_test(case))


# Đăng ký toàn bộ test case từ file JSON ngay khi nạp module
_register_data_driven_tests()


# ==============================================================================
# 6. ĐIỂM CHẠY CHƯƠNG TRÌNH (ENTRY POINT)
# ==============================================================================
if __name__ == "__main__":
    # verbosity=2 in rõ tên hàm, mô tả tiếng Việt và kết quả ok/FAIL của từng test case
    unittest.main(verbosity=2)
