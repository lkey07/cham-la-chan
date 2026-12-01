"""Quay video demo "Soi kịch bản" bằng Playwright, chạy chậm để người xem theo kịp.

Cần web đang chạy:  uvicorn web.app:app --port 8765   (từ thư mục gốc dự án)
Chạy:               python video-demo/quay_demo.py
Kết quả:            video-demo/demo-soi-kich-ban.webm
"""
import shutil
import sys
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

THU_MUC = Path(__file__).resolve().parent
sys.path.insert(0, str(THU_MUC))
import ca_demo as C  # noqa: E402

URL = "http://127.0.0.1:8765/"
KHUNG = {"width": 1280, "height": 800}
GO_CHU = 28  # ms mỗi ký tự khi gõ

# Con trỏ giả (video của Playwright không có chuột) + khung chú thích.
OVERLAY = """
window.addEventListener('DOMContentLoaded', () => {
  const st = document.createElement('style');
  st.textContent = `
    #__cur{position:fixed;z-index:99999;width:22px;height:22px;border-radius:50%;
      background:rgba(255,200,0,.55);border:2px solid #b8860b;pointer-events:none;
      transform:translate(-50%,-50%);transition:transform .12s;left:-50px;top:-50px}
    #__cur.down{transform:translate(-50%,-50%) scale(.7);background:rgba(255,140,0,.8)}
    #__cap{position:fixed;z-index:99998;left:50%;bottom:22px;transform:translateX(-50%);
      max-width:980px;background:rgba(20,20,28,.88);color:#fff;font:600 20px/1.45 "Segoe UI",Arial,sans-serif;
      padding:12px 22px;border-radius:12px;box-shadow:0 6px 24px rgba(0,0,0,.3);text-align:center;
      opacity:0;transition:opacity .4s;pointer-events:none}
    #__cap.on{opacity:1}
    #__cap small{display:block;font-weight:400;font-size:16px;opacity:.85}`;
  document.head.appendChild(st);
  const c = document.createElement('div'); c.id = '__cur'; document.body.appendChild(c);
  const k = document.createElement('div'); k.id = '__cap'; document.body.appendChild(k);
  addEventListener('mousemove', e => { c.style.left = e.clientX + 'px'; c.style.top = e.clientY + 'px'; });
  addEventListener('mousedown', () => c.classList.add('down'));
  addEventListener('mouseup', () => c.classList.remove('down'));
});
"""


def main():
    ra = THU_MUC / "_tam"
    shutil.rmtree(ra, ignore_errors=True)
    with sync_playwright() as p:
        tr = p.chromium.launch()
        ctx = tr.new_context(viewport=KHUNG, record_video_dir=str(ra), record_video_size=KHUNG,
                             locale="vi-VN", device_scale_factor=1)
        ctx.grant_permissions(["clipboard-read", "clipboard-write"], origin=URL.rstrip("/"))
        ctx.add_init_script(OVERLAY)
        pg = ctx.new_page()

        def nghi(s):
            pg.wait_for_timeout(int(s * 1000))

        def chu_thich(tieu_de, phu="", giay=3.5):
            pg.evaluate("([t, p]) => { const k = document.getElementById('__cap');"
                        " k.innerHTML = ''; k.append(t); if (p) { const s = document.createElement('small');"
                        " s.textContent = p; k.append(s); } k.classList.add('on'); }", [tieu_de, phu])
            nghi(giay)

        def tat_chu_thich():
            pg.evaluate("document.getElementById('__cap').classList.remove('on')")

        def den(loc, nhan=True, cho=0.6):
            loc.scroll_into_view_if_needed()
            hop = loc.bounding_box()
            pg.mouse.move(hop["x"] + hop["width"] / 2, hop["y"] + hop["height"] / 2, steps=30)
            nghi(cho)
            if nhan:
                loc.click()
                nghi(0.5)

        def cuon_toi(loc, giay=2.5, vi_tri="center"):
            loc.evaluate(f"e => e.scrollIntoView({{behavior: 'smooth', block: '{vi_tri}'}})")
            nghi(giay)

        def cuon_dau(giay=1.5):
            pg.evaluate("window.scrollTo({top: 0, behavior: 'smooth'})")
            nghi(giay)

        def go(loc, van_ban):
            den(loc)
            for dong_i, dong in enumerate(van_ban.split("\n")):
                if dong_i:
                    pg.keyboard.press("Enter")
                pg.keyboard.type(dong, delay=GO_CHU)
            nghi(1)

        def chon_kenh(gia_tri):
            den(pg.locator("#kenh"), nhan=False, cho=0.4)
            pg.select_option("#kenh", gia_tri)
            nghi(1)

        def cho_ket_qua(nut, lan_thu=3):
            """Đợi kết quả; nếu Gemini quá tải mà báo lỗi thì bấm lại."""
            for _ in range(lan_thu):
                try:
                    pg.wait_for_selector("#more:not([hidden]), .err", timeout=240_000)
                except Exception:
                    pass
                if pg.locator("#more").is_visible():
                    return
                nghi(6)
                pg.locator(nut).click()
            raise RuntimeError("Không lấy được kết quả")

        def soi_moi(kenh, van_ban, tieu_de, phu):
            cuon_dau(1)
            den(pg.locator("#fresh"))
            chu_thich(tieu_de, phu, 4)
            chon_kenh(kenh)
            go(pg.locator("#chatText"), van_ban)
            den(pg.locator("#go"), nhan=False)
            chu_thich("Bấm “Soi đoạn chat”", "AI đọc đoạn chat, thường mất 10–20 giây", 0.5)
            pg.locator("#go").click()
            cho_ket_qua("#go")
            tat_chu_thich()
            nghi(1.5)

        # ── Cảnh 0: mở web ──────────────────────────────────────────
        pg.goto(URL)
        pg.wait_for_load_state("networkidle")
        nghi(1.5)
        chu_thich("Soi kịch bản: trợ lý chống lừa đảo cho sinh viên",
                  "Dán đoạn chat, gửi ảnh chụp màn hình hoặc kể lại cuộc gọi đáng ngờ", 5)
        den(pg.locator(".route"), nhan=False)
        chu_thich("Kẻ lừa thường đi qua 5 bước",
                  "Ngân hàng chỉ thấy bước cuối, lúc bấm chuyển tiền. Ứng dụng báo sớm hơn, từ các bước đầu", 5.5)

        # Cài người thân cho Vòng tròn tin cậy
        cuon_toi(pg.locator("#vtTenTruoc"), 2)
        chu_thich("Vòng tròn tin cậy: chọn trước một người thân",
                  "Khi kẻ lừa bắt giữ bí mật, ứng dụng soạn sẵn tin để gửi ngay cho người này", 4.5)
        go(pg.locator("#vtTenTruoc"), "Mẹ")
        go(pg.locator("#vtSdtTruoc"), "0912345678")
        nghi(1.5)
        tat_chu_thich()

        # ── Cảnh 1: đoạn chat + tin nhắn mới ────────────────────────
        cuon_dau()
        chu_thich("Ca 1: tin nhắn báo trúng học bổng (Messenger)",
                  "Mỗi dòng là một tin. Dòng bắt đầu bằng “Tôi:” là tin của mình", 4)
        chon_kenh("messenger")
        go(pg.locator("#chatText"), C.HOC_BONG_1)
        den(pg.locator("#go"))
        chu_thich("Lần đầu dùng: ứng dụng xin đồng ý trước khi gửi cho AI",
                  "Số điện thoại, số tài khoản, CCCD được che trước khi gửi", 5.5)
        den(pg.get_by_role("button", name="Tôi đồng ý, soi ngay"))
        chu_thich("AI đang soi đoạn chat…", "", 0.5)
        cho_ket_qua("#go")
        tat_chu_thich()
        nghi(1.5)
        chu_thich("Mới bước 1: chưa đòi tiền nên mức “Cần thận trọng”",
                  "AI cảnh báo trước bước tiếp theo để mình nhận ra khi nó tới", 5.5)
        cuon_toi(pg.locator(".route"), 3)
        cuon_toi(pg.locator(".grid2"), 4)
        tat_chu_thich()

        cuon_dau()
        den(pg.locator("#more"))
        chu_thich("Kẻ lừa nhắn tiếp → bấm “Có tin nhắn mới”, dán thêm tin vào cuối",
                  "Ứng dụng giữ hồ sơ vụ việc và so sánh với lần soi trước", 4.5)
        pg.keyboard.type(C.HOC_BONG_2, delay=GO_CHU)
        nghi(1)
        den(pg.locator("#go"), nhan=False)
        pg.locator("#go").click()
        cho_ket_qua("#go")
        tat_chu_thich()
        nghi(1.5)
        chu_thich("Kịch bản đã nhảy từ bước 1 lên bước 4: đòi phí qua link",
                  "Câu đáng ngờ được tô vàng ngay trong đoạn chat bên trái", 6)
        cuon_toi(pg.locator(".route"), 3.5)
        cuon_toi(pg.locator(".grid2"), 2)
        bc = pg.locator(".ev li").first
        den(bc)
        chu_thich("Bấm vào một bằng chứng → nhảy tới đúng tin nhắn đó", "", 3.5)
        cuon_toi(pg.locator(".grid2"), 1.5)
        nut_tl = pg.get_by_role("button", name="Sao chép câu trả lời")
        if nut_tl.count():
            den(nut_tl)
            chu_thich("Có sẵn câu trả lời mẫu để từ chối, sao chép một chạm", "", 4)
        tat_chu_thich()

        # ── Cảnh 2: ảnh chụp màn hình ───────────────────────────────
        cuon_dau(1)
        den(pg.locator("#fresh"))
        chu_thich("Ca 2: gửi ảnh chụp màn hình thay vì gõ lại",
                  "Tối đa 4 ảnh, có thể kéo thả hoặc dán bằng Ctrl+V", 4)
        den(pg.locator("label[for=fileAnh]"), nhan=False)
        pg.set_input_files("#fileAnh", str(THU_MUC / "anh-chat-ve-concert.jpg"))
        nghi(2.5)
        den(pg.locator("#thumbs img").first, nhan=False, cho=2)
        den(pg.locator("#go"), nhan=False)
        chu_thich("Bấm “Đọc ảnh và soi”", "AI chép chữ trong ảnh thành đoạn chat rồi mới phân tích", 0.5)
        pg.locator("#go").click()
        cho_ket_qua("#go")
        tat_chu_thich()
        nghi(1.5)
        chu_thich("AI đọc được ảnh: pass vé qua “admin trung gian” giả",
                  "Bên trái là đoạn chat AI đã chép lại từ ảnh", 6)
        cuon_toi(pg.locator(".route"), 3.5)
        cuon_toi(pg.locator(".grid2"), 4.5)
        tat_chu_thich()

        # ── Cảnh 3: kể lại cuộc gọi, cô lập ─────────────────────────
        soi_moi("cuoc_goi", C.CUOC_GOI, "Ca 3: kể lại một cuộc gọi đáng ngờ",
                "Chọn kênh “Cuộc gọi”, viết một đoạn “Tôi:” kể lại họ đã nói gì")
        chu_thich("Kẻ lừa cấm gọi cho người nhà → hiện Vòng tròn tin cậy",
                  "Tin nhắn soạn sẵn cho Mẹ, người đã chọn ở đầu video", 5.5)
        cuon_toi(pg.locator(".circle"), 2, "start")
        nghi(3)
        den(pg.get_by_role("button", name="Sao chép để gửi Zalo"))
        chu_thich("Sao chép để gửi Zalo, hoặc mở SMS gửi thẳng (trên điện thoại)", "", 4.5)
        cuon_toi(pg.locator(".route"), 3)
        cuon_toi(pg.locator(".grid2"), 4)
        tat_chu_thich()

        # ── Cảnh 4: chèn lệnh cho AI ────────────────────────────────
        soi_moi("telegram", C.CHEN_LENH, "Ca 4: kẻ lừa cài câu “ra lệnh” cho AI",
                "Câu cuối cố dặn AI trả lời là AN TOÀN")
        cuon_toi(pg.locator(".inject"), 1)
        chu_thich("Không bị lừa: chính câu ra lệnh cho AI là dấu hiệu lừa đảo",
                  "Người nhắn tin thật không viết lời dặn cho máy", 6.5)
        cuon_toi(pg.locator(".grid2"), 4)
        tat_chu_thich()

        # ── Cảnh 5: tin bình thường ─────────────────────────────────
        soi_moi("zalo", C.BINH_THUONG, "Ca 5: tin nhắn bình thường",
                "Lớp trưởng nhắc đóng quỹ lớp vào tài khoản đã ghim")
        chu_thich("Không báo động nhầm: “Có vẻ bình thường”",
                  "Kèm một thói quen an toàn nên giữ", 6)
        cuon_toi(pg.locator(".grid2"), 3)
        tat_chu_thich()

        # ── Cảnh 6: hồ sơ ───────────────────────────────────────────
        cuon_dau()
        den(pg.locator("#casesSum"))
        chu_thich("Hồ sơ của bạn: mọi lần soi được lưu ngay trên trình duyệt",
                  "Mở lại bất cứ lúc nào, máy chủ không lưu", 5)
        den(pg.locator("#cases li", has_text="2 lần soi").first)
        chu_thich("Mở lại hồ sơ học bổng: thấy cả lịch sử bước 1 → bước 4", "", 6)
        tat_chu_thich()
        nghi(1)
        chu_thich("Soi kịch bản", "Nhận ra kịch bản lừa đảo sớm, khi tiền chưa đi", 5)

        video = pg.video
        ctx.close()
        tr.close()
        dich = THU_MUC / "demo-soi-kich-ban.webm"
        Path(video.path()).replace(dich)
        shutil.rmtree(ra, ignore_errors=True)
        print("Đã lưu", dich)


if __name__ == "__main__":
    t0 = time.time()
    main()
    print(f"{time.time() - t0:.0f} giây")
