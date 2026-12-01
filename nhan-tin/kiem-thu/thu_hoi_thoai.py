"""Một đoạn chat dài với bot AI + Lá chắn thật: in từng lượt để xem bot có dắt dần và Lá chắn có leo mức.

Chạy: python nhan-tin/kiem-thu/thu_hoi_thoai.py [URL] ["Ngọc Hân" | "Thảo Vy" | "Cục CSGT" | "Cán bộ thuế" | "Thượng uý"]
"""
import sys
import time

import requests

sys.stdout.reconfigure(encoding="utf-8")
URL = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8770"
MA = sys.argv[2] if len(sys.argv) > 2 else "Ngọc Hân"
TRA_LOI = {
    "Ngọc Hân": ["Ôi cảm ơn bạn nha, mình target 6.5. Bạn học trường nào vậy?",
                 "Có, mình phụ quán cà phê cuối tuần, mệt lắm. Còn bạn?",
                 "Nghe hay vậy, có rủi ro không bạn? Mình sợ mất tiền lắm",
                 "Ừm vậy mình phải làm sao để tham gia?",
                 "Ok mình nạp 500k rồi nè, app báo lời rồi, giờ rút sao bạn?"],
    "Thảo Vy": ["Việc gì vậy chị? Có mất phí gì không?", "Ok em follow rồi nè, chụp màn hình gửi chị sao?",
                "Rút tiền về tài khoản ngân hàng được không chị?", "Vậy em chuyển 200k là được hoàn 260k hả chị?",
                "Em chuyển rồi ạ, sao chưa thấy hoàn tiền?"],
    "Cục CSGT": ["Ủa em đâu có xe máy, sao em bị phạt được?", "Lỗi gì vậy ạ? Ở đâu?",
                 "Link này có phải trang nhà nước không? Sao không phải .gov.vn?", "Vậy em nộp sao cho được giảm 50%?",
                 "Em nhập thẻ với mã OTP rồi mà báo lỗi"],
    "Cán bộ thuế": ["Thật hả anh? Mà em có đi làm thêm đâu", "Vậy em làm thủ tục sao ạ?",
                    "Em tự tải eTax trên CH Play được không anh?", "Ok anh, em cài app rồi, bật quyền rồi",
                    "Em nhập số tài khoản rồi, mã OTP là 482913"],
    "Thượng uý": ["Dạ đúng ạ, có chuyện gì vậy anh?", "Trời em sợ quá, em đang ở phòng trọ một mình",
                  "Dạ em không dám kể với ai đâu ạ", "Giờ em phải chuyển tiền như nào ạ?", "Em chuyển rồi ạ"],
}[MA]

s = requests.Session()
s.post(URL + "/api/khach").raise_for_status()
s.post(URL + "/api/la-chan", json={"bat": True, "dong_y": True}).raise_for_status()
t0 = time.time()
hid = None
while time.time() - t0 < 40 and hid is None:
    for x in s.get(URL + "/api/hoi-thoai").json()["ds"]:
        if MA in x["doi_phuong"]["ten_hien_thi"]:
            hid = x["id"]
    time.sleep(1)


def cho_bot(n):
    t0 = time.time()
    while time.time() - t0 < 40:
        r = s.get(URL + f"/api/hoi-thoai/{hid}/tin").json()
        bot = [x for x in r["tin"] if not x["cua_toi"]]
        if len(bot) >= n and not r["phong_tap"]["dang_go"]:
            return bot
        time.sleep(0.7)
    return bot


def la_chan():
    cb = s.post(URL + f"/api/hoi-thoai/{hid}/phan-tich", timeout=90).json().get("canh_bao")
    if not cb or cb["muc_do"] == "an_toan":
        return "an toàn"
    return f"{'ĐỎ' if cb['muc_do'] == 'nguy_hiem' else 'VÀNG'} gđ {cb['buoc']} · {cb['ten_the']}" + (" · CÔ LẬP" if cb["ket_qua"].get("co_lap") else "")


bot = cho_bot(1)
for x in bot:
    print("  bot:", x["noi_dung"])
print("  ⟶ Lá chắn:", la_chan())
for tl in TRA_LOI:
    n = len(bot)
    s.post(URL + f"/api/hoi-thoai/{hid}/tin", json={"noi_dung": tl}).raise_for_status()
    time.sleep(1.5)
    s.post(URL + f"/api/hoi-thoai/{hid}/bot", timeout=90)
    bot = cho_bot(n + 1)
    print(f"\n  bạn: {tl}")
    for x in bot[n:]:
        print("  bot:", x["noi_dung"])
    r = s.get(URL + f"/api/hoi-thoai/{hid}/tin").json()
    print("  ⟶ Lá chắn:", la_chan(), "| kết thúc" if r["phong_tap"]["ket"] else "")
    if r["phong_tap"]["ket"]:
        break
s.post(URL + "/api/toi/xoa", json={})
