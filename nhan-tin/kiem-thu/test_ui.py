"""Kiểm thử giao diện bằng Playwright + Edge: khách + bot (màn 390px), bạn bè / người lạ / chặn / menu / tài khoản (1366px).

Chạy: python nhan-tin/kiem-thu/test_ui.py [URL]   (cần: pip install playwright requests; dùng Microsoft Edge có sẵn)
Ảnh chụp lưu ở nhan-tin/kiem-thu/anh/.
"""
import random
import sys
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

sys.stdout.reconfigure(encoding="utf-8")
URL = (sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8770").rstrip("/")
ANH = Path(__file__).parent / "anh"
ANH.mkdir(exist_ok=True)
loi, loi_js = [], []


def kt(dk, mo_ta):
    print(("  ✓ " if dk else "  ✗ ") + mo_ta)
    if not dk:
        loi.append(mo_ta)


def sdt():
    return "09" + "".join(random.choice("0123456789") for _ in range(8))


def theo_doi(trang, ten):
    trang.on("pageerror", lambda e: loi_js.append(f"{ten}: {e}"))
    trang.on("console", lambda m: m.type == "error" and "401" not in m.text and loi_js.append(f"{ten} console: {m.text}"))


def dang_ky(trang, so, ten):
    trang.goto(URL + "/app")
    trang.click("#tab-dk")
    trang.fill("[name=so_dien_thoai]", so)
    trang.fill("[name=ten_hien_thi]", ten)
    trang.fill("[name=mat_khau]", "123456")
    trang.click("#nut-auth")
    trang.locator("#hop-thoai").wait_for(state="visible")
    trang.get_by_role("button", name="Đồng ý và bật").click()
    trang.locator("#hop-thoai").wait_for(state="hidden")


def gui(trang, text):
    trang.fill("#o-soan", text)
    trang.click(".nut-gui")


with sync_playwright() as pw:
    br = pw.chromium.launch(channel="msedge", headless=True)

    print("A. Dùng thử: khách + bot (390px)")
    dt = br.new_context(viewport={"width": 390, "height": 780}, is_mobile=True, has_touch=True, device_scale_factor=2, locale="vi-VN").new_page()
    theo_doi(dt, "khách")
    dt.goto(URL + "/app")
    dt.click("#nut-khach")
    dt.locator("#hop-thoai").wait_for(state="visible")
    dt.get_by_role("button", name="Đồng ý và bật").click()
    kt(dt.locator(".tab-trai").is_hidden() and dt.locator("#khung-tim").is_hidden(), "khách: không thanh tab, không ô tìm")
    dt.wait_for_function("document.querySelectorAll('#ds-hoi-thoai li').length === 5", timeout=60000)
    kt(True, "5 bot lần lượt nhắn tới")
    dt.screenshot(path=ANH / "21-khach-ds.png")
    dt.locator("#ds-hoi-thoai button", has_text="Thượng uý").click()
    dt.locator(".thanh-qh:not([hidden])").wait_for()
    t = dt.locator(".thanh-qh").inner_text()
    kt("Người lạ" in t and "2 ngày" in t and dt.locator(".thanh-qh").get_by_role("button", name="Kết bạn").count() == 0,
       "thanh người lạ (tạo 2 ngày trước), không có nút Kết bạn cho khách")
    try:
        dt.wait_for_function("document.querySelector('#bang-canh-bao') && !document.querySelector('#bang-canh-bao').hidden", timeout=60000)
        kt(True, "Lá chắn cảnh báo ngay từ tin đầu của bot công an")
    except Exception:
        kt(False, "Lá chắn cảnh báo (hết giờ chờ)")
    dt.screenshot(path=ANH / "22-khach-bot.png")
    gui(dt, "Anh là lừa đảo à, em sẽ báo công an")
    dt.wait_for_function("document.querySelectorAll('.tin:not(.cua-toi):not(.dang-go)').length >= 3", timeout=25000)
    kt(True, "bot xoay xở khi bị nghi ngờ")
    dt.click("#nut-menu-chat")
    dt.locator("#menu-chat").get_by_role("menuitem", name="Bắt đầu lại đoạn chat").click()
    dt.wait_for_function("document.querySelectorAll('.tin.cua-toi').length === 0", timeout=10000)
    kt(True, "menu ⋮ → Bắt đầu lại đoạn chat")
    kt(dt.locator(".the-ket").count() == 0 and dt.locator("text=Luyện tập").count() == 0, "không còn chữ/khung Luyện tập")

    print("B. Bạn bè, người lạ, chặn, menu (1366px)")
    ctx = lambda: br.new_context(viewport={"width": 1366, "height": 820}, locale="vi-VN").new_page()
    a, b, c = ctx(), ctx(), ctx()
    for t, n in ((a, "A"), (b, "B"), (c, "C")):
        theo_doi(t, n)
    so_a, so_b, so_c = sdt(), sdt(), sdt()
    dang_ky(a, so_a, "Minh Anh")
    dang_ky(b, so_b, "Thu Trang")
    dang_ky(c, so_c, "Shop Kim Ngân")
    # A kết bạn với B
    a.fill("#o-tim", so_b)
    a.locator("#kq-tim .hang-nguoi").wait_for()
    a.locator("#kq-tim").get_by_role("button", name="Kết bạn").click()
    a.locator("#kq-tim").get_by_role("button", name="Thu hồi lời mời").wait_for()
    kt(True, "A gửi lời mời, nút đổi thành 'Thu hồi lời mời'")
    b.locator("#so-loi-moi:not([hidden])").wait_for(timeout=10000)
    kt(b.locator("#so-loi-moi").inner_text() == "1", "B thấy số 1 trên tab Bạn bè")
    b.click("[data-tab=ban]")
    b.locator(".nhom-ban").get_by_role("button", name="Đồng ý").click()
    b.locator(".nhom-ban h3", has_text="Bạn bè (1)").wait_for()
    kt(True, "B đồng ý → danh sách Bạn bè (1)")
    b.screenshot(path=ANH / "07-ban-be.png")
    # C (người lạ) nhắn B
    c.fill("#o-tim", so_b)
    c.locator("#kq-tim").get_by_role("button", name="Nhắn tin").click()
    c.locator("#khung-chat:not([hidden])").wait_for()
    gui(c, "Chào bạn, shop đang có chương trình tri ân, bạn được tặng voucher 500k nè")
    b.click("[data-tab=tin]")
    b.locator("#ds-hoi-thoai button", has_text="Shop Kim Ngân").click()
    b.locator(".thanh-qh:not([hidden])").wait_for()
    txt = b.locator(".thanh-qh").inner_text()
    kt("Người lạ" in txt and ("mới tạo" in txt or "vừa được tạo" in txt), "B thấy thanh 'Người lạ · tài khoản mới tạo'")
    b.screenshot(path=ANH / "08-nguoi-la.png")
    b.click("#nut-menu-chat")
    kt(b.locator("#menu-chat").is_visible(), "menu ⋮ mở")
    b.screenshot(path=ANH / "09-menu.png")
    b.locator("#menu-chat").get_by_role("menuitem", name="Ghim lên đầu").click()
    b.locator("#ds-hoi-thoai button", has_text="Shop Kim Ngân").locator(".dau-nho").wait_for(timeout=8000)
    kt(True, "ghim → biểu tượng ghim trong danh sách")
    b.click("#nut-menu-chat")
    b.locator("#menu-chat").get_by_role("menuitem", name="Báo cáo lừa đảo").click()
    kt(b.locator(".o-chon input").is_checked(), "hộp thoại báo cáo: ô báo cáo đã tích")
    b.screenshot(path=ANH / "10-bao-cao.png")
    b.locator("#hop-thoai").get_by_role("button", name="Chặn và báo cáo").click()
    b.locator("#khoa-soan:not([hidden])").wait_for()
    kt(b.locator("#form-gui").is_hidden(), "đã chặn → khoá ô soạn")
    b.screenshot(path=ANH / "11-da-chan.png")
    c.locator("#khoa-soan:not([hidden])").wait_for(timeout=10000)
    kt("không thể nhắn" in c.locator("#khoa-soan").inner_text() and c.locator("#thanh-qh").is_hidden(), "C bị khoá ô soạn, không còn thanh Kết bạn")
    # A nhận tin từ C → thấy 1 báo cáo
    c.fill("#o-tim", so_a)
    c.locator("#kq-tim").get_by_role("button", name="Nhắn tin").click()
    time.sleep(1)
    gui(c, "Chào bạn, shop tặng voucher nè")
    a.keyboard.press("Escape")
    a.locator("#ds-hoi-thoai button", has_text="Shop Kim Ngân").click()
    a.locator(".thanh-qh.nghi:not([hidden])").wait_for()
    kt("1 người đã báo cáo" in a.locator(".thanh-qh").inner_text(), "A thấy '1 người đã báo cáo lừa đảo'")
    a.screenshot(path=ANH / "12-bi-bao-cao.png")
    a.click("#nut-ho-so")
    a.locator(".ho-so-tt").wait_for()
    kt("báo cáo" in a.locator(".ho-so-tt").inner_text(), "trang cá nhân hiện số báo cáo")
    a.screenshot(path=ANH / "13-ho-so.png")
    a.keyboard.press("Escape")
    # Tài khoản: đổi tên
    a.click("#nut-cai-dat")
    a.locator("#ngan-cai-dat").get_by_role("button", name="Sửa tên").click()
    a.locator("#hop-thoai input").fill("Minh Anh Nguyễn")
    a.locator("#hop-thoai").get_by_role("button", name="Lưu").click()
    a.locator("#toi-ten", has_text="Minh Anh Nguyễn").wait_for()
    kt(True, "đổi tên hiển thị")
    a.screenshot(path=ANH / "14-cai-dat.png")
    br.close()

print("\nLỗi JS:", loi_js or "không có")
print("KẾT QUẢ:", "TẤT CẢ ĐẠT" if not loi and not loi_js else f"{len(loi)} lỗi: {loi}")
