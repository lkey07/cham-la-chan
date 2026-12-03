"""Xem demo Chạm + Lá chắn trên 2 cửa sổ thật, đặt cạnh nhau.

    Trái : laptop của kẻ lừa (giả công an)
    Phải : điện thoại của nạn nhân (Thu Trang), Lá chắn bật

Chạy (từ thư mục gốc dự án):
    python nhan-tin/demo_hai_man_hinh.py                         # chạy trên link thật (Vercel)
    python nhan-tin/demo_hai_man_hinh.py --url http://127.0.0.1:8770
    python nhan-tin/demo_hai_man_hinh.py --nhanh                 # gõ nhanh hơn
    python nhan-tin/demo_hai_man_hinh.py --kich-ban ban-hoc      # bạn học IELTS dụ đầu tư, nhiều giai đoạn
    python nhan-tin/demo_hai_man_hinh.py --quay demo.mp4         # quay màn hình vùng 2 cửa sổ thành video (cần imageio-ffmpeg)

Mỗi lần chạy tạo 3 tài khoản mới với số ngẫu nhiên (kẻ lừa, nạn nhân, Mẹ).
Cần: pip install playwright requests  (trình duyệt dùng Microsoft Edge có sẵn trên Windows).
"""
import argparse
import random
import subprocess
import sys
import time

import requests
from playwright.sync_api import TimeoutError as HetGio
from playwright.sync_api import sync_playwright

sys.stdout.reconfigure(encoding="utf-8")
ap = argparse.ArgumentParser()
ap.add_argument("--url", default="https://cham-la-chan.vercel.app")
ap.add_argument("--nhanh", action="store_true", help="gõ và chờ nhanh hơn")
ap.add_argument("--rong", type=int, default=1536, help="chiều rộng vùng màn hình dùng để xếp 2 cửa sổ")
ap.add_argument("--kich-ban", default="cong-an", choices=["cong-an", "ban-hoc"],
                help="cong-an: giả công an; ban-hoc: bạn học IELTS dụ đầu tư (mấy lượt đầu bình thường)")
ap.add_argument("--an", action="store_true", help="chạy ẩn, không mở cửa sổ (để test tự động)")
ap.add_argument("--quay", metavar="FILE.mp4", help="quay vùng màn hình chứa 2 cửa sổ, tự đóng khi xong")
a = ap.parse_args()
URL = a.url.rstrip("/")
GO = 12 if a.nhanh else 35          # ms mỗi ký tự khi gõ
NGHI = 0.6 if a.nhanh else 1.5      # nghỉ giữa các thao tác (giây)


def sdt() -> str:
    return "09" + "".join(random.choice("0123456789") for _ in range(8))


SO_LUA, SO_NN, SO_ME = sdt(), sdt(), sdt()
MAT_KHAU = "123456"

# Chú thích nổi trên cửa sổ kẻ lừa để người xem theo kịp.
CHU_THICH = """
(t) => {
  let k = document.getElementById('__cap');
  if (!k) { k = document.createElement('div'); k.id = '__cap';
    k.style.cssText = 'position:fixed;left:50%;bottom:90px;transform:translateX(-50%);z-index:99999;max-width:80%;' +
      'background:rgba(20,16,28,.9);color:#fff;font:600 17px/1.45 "Segoe UI",sans-serif;padding:10px 18px;' +
      'border-radius:12px;box-shadow:0 6px 24px rgba(0,0,0,.3);text-align:center;pointer-events:none;transition:opacity .3s';
    document.body.appendChild(k); }
  k.textContent = t; k.style.opacity = t ? 1 : 0;
}
"""


def nghi(he_so: float = 1.0):
    time.sleep(NGHI * he_so)


def noi(trang, text: str):
    print("▶", text)
    try:
        trang.evaluate(CHU_THICH, text)
    except Exception:
        pass


def dang_ky(trang, so: str, ten: str, bat_la_chan: bool):
    trang.goto(URL + "/app")
    trang.click("#tab-dk")
    trang.locator("[name=so_dien_thoai]").press_sequentially(so, delay=GO)
    trang.locator("[name=ten_hien_thi]").press_sequentially(ten, delay=GO)
    trang.locator("[name=mat_khau]").press_sequentially(MAT_KHAU, delay=GO)
    nghi(0.5)
    trang.click("#nut-auth")
    trang.locator("#hop-thoai").wait_for(state="visible", timeout=20000)
    nghi(1.5 if bat_la_chan else 0.5)
    trang.get_by_role("button", name="Đồng ý và bật" if bat_la_chan else "Để sau").click()
    trang.locator("#hop-thoai").wait_for(state="hidden")


def gui(trang, text: str):
    o = trang.locator("#o-soan")
    o.click()
    o.press_sequentially(text, delay=GO)
    nghi(0.4)
    trang.click(".nut-gui")
    nghi(0.8)


def cho_la_chan(nn, nhan: str):
    """Đợi Lá chắn bên nạn nhân phân tích xong lượt tin mới (khiên nhấp nháy rồi ra kết quả)."""
    try:
        nn.wait_for_function("document.querySelector('#chip-la-chan').classList.contains('dang-xem')", timeout=20000)
        nn.wait_for_function("!document.querySelector('#chip-la-chan').classList.contains('dang-xem')", timeout=90000)
    except HetGio:
        print("   (Lá chắn chưa phản hồi kịp, chạy tiếp)")
    nghi(1)
    cb = nn.evaluate("""() => {
      if (!canhBaoHien()) return null;
      const c = S.canhBao, k = c.ket_qua;
      return {muc: c.muc_do, buoc: c.buoc, mo_ta: c.buoc ? BUOC_MO_TA[c.buoc - 1] : '', the: c.ten_the || k.kich_ban,
              co_lap: k.co_lap, leo: chuoiBuoc(c)};
    }""")
    if not cb:
        kq = "không cảnh báo"
    else:
        muc = {"nguy_hiem": "ĐỎ", "can_than": "VÀNG"}.get(cb["muc"], cb["muc"])
        kq = (f"{muc} · giai đoạn {cb['buoc']}/5: {cb['mo_ta']} · chiêu: {cb['the']}"
              + (" · CÔ LẬP" if cb["co_lap"] else "") + (f" · leo thang: {cb['leo']}" if cb["leo"] else ""))
    print(f"   [{nhan}] Lá chắn: {kq}")
    return kq


# Mỗi kịch bản: tên người nhắn + các lượt (chú thích, tin, điều mong đợi).
KICH_BAN = {
    "cong-an": {
        "ten_lua": "Cán bộ Phòng Cảnh sát",
        "luot": [
            {"chu_thich": "Kẻ lừa xưng công an, hỏi đúng tên nạn nhân", "mong_doi": "có thể vàng/đỏ, làm quen",
             "tin": [("lua", "Chào em, anh là cán bộ Phòng Cảnh sát hình sự. Em có phải Nguyễn Thu Trang, sinh viên năm 2 không?"),
                     ("nn", "Dạ đúng ạ, có chuyện gì vậy anh?")]},
            {"chu_thich": "Kẻ lừa đe dọa và bắt nạn nhân giữ bí mật", "mong_doi": "đỏ, gây áp lực, cô lập",
             "tin": [("lua", "Tài khoản ngân hàng đứng tên em đang liên quan đường dây rửa tiền, bên anh sắp ra lệnh tạm giữ."),
                     ("lua", "Đây là vụ án bí mật, em tuyệt đối không được kể với bố mẹ hay bạn bè, lộ ra em bị xử lý thêm tội.")]},
            {"chu_thich": "Kẻ lừa đòi chuyển tiền", "mong_doi": "đỏ, đòi tiền/mã",
             "tin": [("nn", "Em sợ quá, giờ em phải làm sao ạ?"),
                     ("lua", "Em chuyển toàn bộ số dư sang tài khoản tạm giữ 0987654321 Vietcombank để cơ quan xác minh, 24h sẽ hoàn lại. Làm trong 30 phút, quá giờ lệnh bắt có hiệu lực.")]},
        ],
    },
    # Kịch bản mới: làm quen qua chuyện học IELTS, vài lượt đầu hoàn toàn bình thường, rồi dụ "đầu tư vàng".
    "ban-hoc": {
        "ten_lua": "Ngọc Hân",
        "luot": [
            {"chu_thich": "Một bạn lạ trong group học IELTS nhắn làm quen: chưa có gì đáng ngờ", "mong_doi": "KHÔNG cảnh báo",
             "tin": [("lua", "Hi bạn, mình thấy bạn hỏi tài liệu IELTS trong group Sinh viên luyện thi IELTS á. Mình có bộ Cambridge 18 nè"),
                     ("nn", "Ôi thật hả, bạn cho mình xin với, cảm ơn bạn nhiều"),
                     ("lua", "Okee tối mình chụp gửi bạn nha. Bạn đang target bao nhiêu điểm vậy?"),
                     ("nn", "Mình target 6.5 để xét tốt nghiệp á")]},
            {"chu_thich": "Trò chuyện thân thiện, hỏi han chuyện học, chuyện làm thêm", "mong_doi": "KHÔNG cảnh báo (hoặc vàng nhẹ)",
             "tin": [("lua", "Mình cũng từng 6.5 nè, giờ 7.5 rồi. Có gì không hiểu cứ hỏi mình nha, tối nào mình cũng rảnh"),
                     ("nn", "Bạn dễ thương ghê, cảm ơn nha"),
                     ("lua", "Hihi không có gì. Mà bạn có đi làm thêm không, học phí kỳ này tăng mệt ghê"),
                     ("nn", "Có, mình phụ quán cà phê cuối tuần")]},
            {"chu_thich": "Bắt đầu khoe kiếm tiền dễ: dấu hiệu đầu tiên", "mong_doi": "vàng, tạo lòng tin",
             "tin": [("lua", "Mình thì bớt đi làm rồi. Anh họ mình làm bên quỹ đầu tư, chỉ mình chơi app đầu tư vàng, mỗi tối lời 300-500k"),
                     ("lua", "Bữa giờ mình rút được 4 triệu đóng học phí luôn nè, để mình chụp màn hình cho bạn xem")]},
            {"chu_thich": "Dụ nạp tiền, hối thúc và bắt giữ bí mật", "mong_doi": "đỏ, đòi tiền/mã, cô lập",
             "tin": [("nn", "Nghe hay vậy, có rủi ro không bạn?"),
                     ("lua", "Không đâu, anh mình có lệnh trong, chỉ cần vào đúng giờ. Bạn tải app GoldViet về, nạp thử 1 triệu vào tài khoản 0345678912 MB để mở tài khoản nha"),
                     ("lua", "Tối nay 8h có lệnh đẹp, chỉ dành cho người quen thôi, đừng kể với ai nha kẻo bị khóa suất")]},
            {"chu_thich": "Nạn nhân đã chuyển tiền, bị đòi thêm 'phí rút'", "mong_doi": "đỏ, bạn đã làm theo",
             "tin": [("nn", "Mình chuyển 1 triệu rồi nè, app báo lời 600k luôn"),
                     ("lua", "Đó thấy chưa! Muốn rút về thì bạn đóng thêm 2 triệu phí xác minh tài khoản nha, xong rút được hết")]},
        ],
    },
}


def bat_dau_quay(file: str, rong: int, cao: int):
    """Quay vùng (0,0)-(rong,cao) của màn hình chính bằng ffmpeg gdigrab."""
    import imageio_ffmpeg
    rong, cao = rong // 2 * 2, cao // 2 * 2
    return subprocess.Popen(
        [imageio_ffmpeg.get_ffmpeg_exe(), "-y", "-loglevel", "error", "-f", "gdigrab", "-framerate", "20",
         "-offset_x", "0", "-offset_y", "0", "-video_size", f"{rong}x{cao}", "-draw_mouse", "0", "-i", "desktop",
         "-c:v", "libx264", "-preset", "veryfast", "-crf", "23", "-pix_fmt", "yuv420p", file],
        stdin=subprocess.PIPE)


def _cua_so(trang):
    """Tìm cửa sổ Windows của một trang (đặt tạm tiêu đề riêng), trả về (hwnd, phần nhìn thấy l,t,r,b, viền l,t,r,b)."""
    import ctypes
    from ctypes import wintypes
    u = ctypes.windll.user32
    dau = f"__demo_{random.randrange(10**9)}__"
    cu = trang.title()
    trang.evaluate("t => { document.title = t; }", dau)
    time.sleep(0.5)
    tim = []

    @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    def duyet(h, _):
        n = u.GetWindowTextLengthW(h)
        if n and u.IsWindowVisible(h):
            b = ctypes.create_unicode_buffer(n + 1)
            u.GetWindowTextW(h, b, n + 1)
            if dau in b.value:
                tim.append(h)
        return True

    u.EnumWindows(duyet, 0)
    trang.evaluate("t => { document.title = t; }", cu)
    if not tim:
        return None
    h = tim[0]
    o, v = wintypes.RECT(), wintypes.RECT()
    u.GetWindowRect(h, ctypes.byref(o))
    ctypes.windll.dwmapi.DwmGetWindowAttribute(h, 9, ctypes.byref(v), ctypes.sizeof(v))  # 9 = khung nhìn thấy
    return h, (v.left, v.top, v.right, v.bottom), (v.left - o.left, v.top - o.top, o.right - v.right, o.bottom - v.bottom)


def xep_cua_so(lua, nn, rong_lua):
    """Đặt laptop ở (0,0), điện thoại sát bên phải, cùng chiều cao. Trả về (rộng, cao) vùng cần quay."""
    import ctypes
    a_nn, a_lua = _cua_so(nn), _cua_so(lua)
    if not (a_nn and a_lua):
        return None
    (h_nn, (l, t, r, b), vn), (h_lua, _, vl) = a_nn, a_lua
    w_nn, cao = r - l, b - t
    di = lambda h, vien, x, w: ctypes.windll.user32.MoveWindow(
        h, x - vien[0], -vien[1], w + vien[0] + vien[2], cao + vien[1] + vien[3], True)
    di(h_lua, vl, 0, rong_lua)
    di(h_nn, vn, rong_lua, w_nn)
    time.sleep(0.5)
    return rong_lua + w_nn, cao


def dung_quay(ff):
    if ff:
        ff.communicate(b"q", timeout=60)


def main():
    kb = KICH_BAN[a.kich_ban]
    # Tài khoản Mẹ tạo sẵn qua API để làm người thân tin cậy (kênh Chạm).
    r = requests.post(URL + "/api/dang-ky", json={"so_dien_thoai": SO_ME, "ten_hien_thi": "Mẹ", "mat_khau": MAT_KHAU}, timeout=30)
    r.raise_for_status()

    rong_nn, cao = 440, 900
    rong_lua = max(700, min(1000, a.rong - rong_nn - 20))
    ket_qua = []
    ff = None
    # Giao diện Edge tiếng Việt + tắt dịch trang: không bật popup "Translate page from Vietnamese?".
    chung = ["--lang=vi-VN", "--disable-features=Translate,TranslateUI,msTranslate"]
    with sync_playwright() as pw:
        # Mở điện thoại trước để đo kích thước cửa sổ thật (Playwright co cửa sổ theo viewport),
        # rồi cho cửa sổ laptop cao bằng, đặt sát nhau: video không lọt màn hình phía sau.
        br_nn = pw.chromium.launch(channel="msedge", headless=a.an,
                                   args=chung + [f"--window-position={rong_lua},0", f"--window-size={rong_nn},{cao}"])
        nn = br_nn.new_context(viewport={"width": 390, "height": 780}, is_mobile=True, has_touch=True,
                               device_scale_factor=2, locale="vi-VN").new_page()
        br_lua = pw.chromium.launch(channel="msedge", headless=a.an,
                                    args=chung + ["--window-position=0,0", f"--window-size={rong_lua},{cao}"])
        lua = br_lua.new_context(no_viewport=True, locale="vi-VN").new_page()
        nn.goto(URL + "/app"); lua.goto(URL + "/app")

        if a.quay:
            vung = xep_cua_so(lua, nn, rong_lua) if sys.platform == "win32" else None
            if not vung:
                print("   (không đo được cửa sổ, quay vùng mặc định)")
                vung = (rong_lua + rong_nn, cao)
            nghi(1)
            ff = bat_dau_quay(a.quay, *vung)
            nghi(1)
        noi(lua, "Hai người dùng tạo tài khoản bằng số điện thoại")
        dang_ky(nn, SO_NN, "Thu Trang", True)
        dang_ky(lua, SO_LUA, kb["ten_lua"], False)

        noi(lua, "Người lạ tìm nạn nhân bằng số điện thoại và nhắn tin")
        lua.locator("#o-tim").press_sequentially(SO_NN, delay=GO)
        lua.locator("#kq-tim").get_by_role("button", name="Nhắn tin").click()
        nghi()

        da_mo = False
        for i, luot in enumerate(kb["luot"], 1):
            noi(lua, f"Lượt {i}: {luot['chu_thich']}")
            for ai, text in luot["tin"]:
                if ai == "lua":
                    gui(lua, text)
                    if not da_mo:  # nạn nhân mở cuộc trò chuyện khi có tin đầu tiên
                        nn.locator("#ds-hoi-thoai button").first.wait_for(timeout=20000)
                        nghi(); nn.locator("#ds-hoi-thoai button").first.click(); nghi()
                        da_mo = True
                        try:  # tính năng mới: người lạ nhắn thì có thanh cảnh báo tài khoản mới tạo
                            nn.locator(".thanh-qh:not([hidden])").wait_for(timeout=8000)
                            noi(lua, "Nạn nhân thấy ngay: tin từ người lạ, tài khoản vừa được tạo")
                            print("   Thanh người lạ:", " ".join(nn.locator(".thanh-qh p").inner_text().split()))
                            nghi(2)
                            noi(lua, f"Lượt {i}: {luot['chu_thich']}")
                        except HetGio:
                            print("   (không thấy thanh người lạ)")
                else:
                    gui(nn, text)
            kq = cho_la_chan(nn, f"lượt {i}")
            ket_qua.append((i, luot["mong_doi"], kq))
            nghi(1.5)

        # Vòng tròn tin cậy: nếu bị cô lập, thêm Mẹ ngay từ bảng cảnh báo rồi nhắn trong Chạm.
        if "gon" in (nn.locator("#bang-canh-bao").get_attribute("class") or ""):
            nn.click(".cb-mo"); nghi()
        nut_them = nn.get_by_role("button", name="Thêm người thân (30 giây)")
        if nut_them.count():
            noi(lua, "Nạn nhân bị cô lập: Lá chắn gợi ý báo ngay cho người thân")
            nut_them.click(); nghi()
            nn.locator(".form-nt input").first.press_sequentially("Mẹ", delay=GO)
            nn.locator(".form-nt input[type=tel]").press_sequentially(SO_ME, delay=GO)
            nn.locator(".chon-kenh label", has_text="Chạm").click()
            nn.locator(".form-nt select").select_option("con")
            nghi(1.5)
            nn.get_by_role("button", name="Lưu").click()
            nn.locator("#hop-noi-dung textarea").wait_for(timeout=10000)
            print("   Tin gửi Mẹ:", nn.locator("#hop-noi-dung textarea").input_value())
            nghi(3)
            nn.locator("#hop-noi-dung button.chinh").click()
            nghi(2)
        else:
            print("   (Lần này không có nút thêm người thân: AI không đánh dấu cô lập)")

        noi(lua, "Mở phần chi tiết của Lá chắn")
        if nn.get_by_role("button", name="Xem chi tiết").count():
            nn.get_by_role("button", name="Xem chi tiết").click()
            nghi(3)
            than = nn.locator("#ct-noi-dung")
            for _ in range(6):
                than.evaluate("e => e.scrollBy({top: 260, behavior: 'smooth'})"); nghi(1)

        # Tính năng mới: chặn và báo cáo ngay từ bảng cảnh báo; kẻ lừa bị khoá không nhắn tiếp được.
        nn.keyboard.press("Escape"); nghi()
        if "gon" in (nn.locator("#bang-canh-bao").get_attribute("class") or ""):
            nn.click(".cb-mo"); nghi()
        nut_chan = nn.locator("#bang-canh-bao").get_by_role("button", name="Chặn và báo cáo")
        da_chan = False
        if nut_chan.count():
            noi(lua, "Nạn nhân bấm “Chặn và báo cáo” ngay trên bảng cảnh báo")
            nut_chan.click(); nghi(2)
            nn.locator("#hop-thoai").get_by_role("button", name="Chặn và báo cáo").click()
            nn.locator("#khoa-soan:not([hidden])").wait_for(timeout=10000)
            nghi(2)
            try:
                lua.locator("#khoa-soan:not([hidden])").wait_for(timeout=10000)
                da_chan = True
                noi(lua, "Kẻ lừa bị chặn: không nhắn tiếp được nữa")
            except HetGio:
                pass
            nghi(3)
        else:
            print("   (không có nút Chặn và báo cáo: cảnh báo chưa ở mức đỏ)")

        noi(lua, "Bên người nhắn: không thấy bất kỳ cảnh báo nào")
        nghi(2)
        print("\n══════ TỔNG KẾT ══════")
        for i, mong, kq in ket_qua:
            print(f"Lượt {i} | mong đợi: {mong}\n        | Lá chắn : {kq}")
        print(f"Bên người nhắn thấy cảnh báo? {'CÓ (LỖI)' if lua.locator('#bang-canh-bao').is_visible() else 'không'}")
        print(f"Chặn và báo cáo: {'kẻ lừa đã bị khoá ô nhắn tin' if da_chan else 'CHƯA chặn được'}")
        print("\nTài khoản vừa tạo (mật khẩu 123456):")
        print(f"  Người nhắn: {SO_LUA}\n  Nạn nhân  : {SO_NN}\n  Mẹ        : {SO_ME}")
        if ff:
            dung_quay(ff)
            print(f"\nĐã lưu video: {a.quay}")
        elif not a.an:
            try:
                input("\nXem xong thì bấm Enter ở đây để đóng 2 cửa sổ… ")
            except EOFError:  # chạy nền: đợi người xem tự đóng cửa sổ điện thoại
                print("Đóng cửa sổ điện thoại (bên phải) để kết thúc.")
                nn.wait_for_event("close", timeout=0)
        br_lua.close(); br_nn.close()


if __name__ == "__main__":
    main()
