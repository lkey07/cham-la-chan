"""Kiểm thử API: bạn bè, chặn/báo cáo, tài khoản, tuỳ chọn đoạn chat, khách + bot dùng thử (bot gọi Gemini thật).

Chạy: python nhan-tin/kiem-thu/test_api.py [URL]   (mặc định http://127.0.0.1:8770; link thật: https://cham-la-chan.vercel.app)
Mỗi lần chạy tạo vài tài khoản thử với số ngẫu nhiên 09xxxxxxxx.
"""
import random
import sys
import time

import requests

sys.stdout.reconfigure(encoding="utf-8")
URL = (sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8770").rstrip("/")
loi = []


def kt(dk, mo_ta):
    print(("  ✓ " if dk else "  ✗ ") + mo_ta)
    if not dk:
        loi.append(mo_ta)


def sdt():
    return "09" + "".join(random.choice("0123456789") for _ in range(8))


def tao(ten):
    s = requests.Session()
    so = sdt()
    r = s.post(URL + "/api/dang-ky", json={"so_dien_thoai": so, "ten_hien_thi": ten, "mat_khau": "123456"})
    r.raise_for_status()
    s.so = so
    s.id = r.json()["id"]
    return s


print("1. Bạn bè")
a, b, c = tao("An"), tao("Bình"), tao("Chi")
r = a.get(URL + "/api/tim", params={"q": b.so}).json()
kt(r and r[0]["quan_he"]["ban"] is None, "tìm thấy, chưa là bạn")
a.post(URL + f"/api/ban-be/{b.id}", json={"hanh_dong": "moi"}).raise_for_status()
kt(b.get(URL + "/api/hoi-thoai").json()["loi_moi"] == 1, "B thấy 1 lời mời")
kt(a.get(URL + "/api/ban-be").json()["loi_moi_di"][0]["id"] == b.id, "A thấy lời mời đã gửi")
r = b.post(URL + f"/api/ban-be/{a.id}", json={"hanh_dong": "chap_nhan"}).json()
kt(r["quan_he"]["ban"] == "ban", "B chấp nhận → bạn bè")
kt(a.get(URL + "/api/ban-be").json()["ban"][0]["id"] == b.id, "A có B trong danh sách bạn")
# mời chéo: C mời A, A bấm "moi" → thành bạn luôn
c.post(URL + f"/api/ban-be/{a.id}", json={"hanh_dong": "moi"})
r = a.post(URL + f"/api/ban-be/{c.id}", json={"hanh_dong": "moi"}).json()
kt(r["quan_he"]["ban"] == "ban", "mời ngược khi đã có lời mời → thành bạn")
a.post(URL + f"/api/ban-be/{c.id}", json={"hanh_dong": "huy"})
kt(len(a.get(URL + "/api/ban-be").json()["ban"]) == 1, "huỷ kết bạn với C")

print("2. Người lạ nhắn, chặn, báo cáo")
h = c.post(URL + "/api/hoi-thoai", json={"voi_id": b.id}).json()["id"]
c.post(URL + f"/api/hoi-thoai/{h}/tin", json={"noi_dung": "chào bạn"}).raise_for_status()
r = b.get(URL + f"/api/hoi-thoai/{h}/tin").json()
kt(r["quan_he"]["ban"] is None and r["quan_he"]["tham_gia"] > 0 and r["quan_he"]["so_bao_cao"] == 0, "B thấy C là người lạ, có ngày tham gia")
ds = b.get(URL + "/api/hoi-thoai").json()["ds"]
kt(any(x["id"] == h and not x["ban_be"] for x in ds), "danh sách: ban_be=false")
b.post(URL + f"/api/nguoi/{c.id}/chan", json={"chan": True, "bao_cao": True}).raise_for_status()
r = c.post(URL + f"/api/hoi-thoai/{h}/tin", json={"noi_dung": "sao không trả lời"})
kt(r.status_code == 403, "C bị chặn không gửi được (403)")
kt(c.get(URL + "/api/tim", params={"q": b.so}).json() == [], "C không tìm thấy B nữa")
r = c.post(URL + f"/api/ban-be/{b.id}", json={"hanh_dong": "moi"})
kt(r.status_code == 403, "C không mời kết bạn được")
# A nhận tin từ C: thấy 1 báo cáo
h2 = c.post(URL + "/api/hoi-thoai", json={"voi_id": a.id}).json()["id"]
c.post(URL + f"/api/hoi-thoai/{h2}/tin", json={"noi_dung": "hello"})
kt(a.get(URL + f"/api/hoi-thoai/{h2}/tin").json()["quan_he"]["so_bao_cao"] == 1, "A thấy C có 1 báo cáo")
kt(b.get(URL + "/api/ban-be").json()["da_chan"][0]["bao_cao"] is True, "B thấy C trong danh sách đã chặn")
b.post(URL + f"/api/nguoi/{c.id}/chan", json={"chan": False})
kt(c.post(URL + f"/api/hoi-thoai/{h}/tin", json={"noi_dung": "ok"}).status_code == 200, "bỏ chặn → gửi lại được")
kt(b.get(URL + f"/api/nguoi/{c.id}").json()["so_bao_cao"] == 0, "bỏ chặn cũng rút báo cáo")
kt(a.get(URL + f"/api/nguoi/{999999}").status_code == 404, "không xem hồ sơ người không liên hệ")

print("3. Tuỳ chọn đoạn chat")
a.post(URL + f"/api/hoi-thoai/{h2}/tuy-chon", json={"ghim": True, "tat_bao": True})
ds = a.get(URL + "/api/hoi-thoai").json()["ds"]
kt(ds[0]["id"] == h2 and ds[0]["ghim"] and ds[0]["tat_bao"], "ghim lên đầu + tắt thông báo")
a.post(URL + f"/api/hoi-thoai/{h2}/xoa")
kt(all(x["id"] != h2 for x in a.get(URL + "/api/hoi-thoai").json()["ds"]), "xoá phía mình → ẩn khỏi danh sách")
kt(a.get(URL + f"/api/hoi-thoai/{h2}/tin").json()["tin"] == [], "xoá phía mình → không còn tin")
kt(len(c.get(URL + f"/api/hoi-thoai/{h2}/tin").json()["tin"]) == 1, "người kia vẫn còn tin")
c.post(URL + f"/api/hoi-thoai/{h2}/tin", json={"noi_dung": "tin mới"})
r = a.get(URL + f"/api/hoi-thoai/{h2}/tin").json()["tin"]
kt(len(r) == 1 and r[0]["noi_dung"] == "tin mới", "có tin mới → hiện lại, chỉ tin mới")

print("4. Tài khoản")
kt(a.put(URL + "/api/toi", json={"ten_hien_thi": "  An  Nguyễn "}).json()["ten_hien_thi"] == "An Nguyễn", "đổi tên")
kt(a.post(URL + "/api/toi/mat-khau", json={"cu": "sai", "moi": "abcdef"}).status_code == 400, "sai mật khẩu cũ → 400")
kt(a.post(URL + "/api/toi/mat-khau", json={"cu": "123456", "moi": "abcdef"}).ok, "đổi mật khẩu")
kt(requests.post(URL + "/api/dang-nhap", json={"so_dien_thoai": a.so, "mat_khau": "abcdef"}).ok, "đăng nhập bằng mật khẩu mới")
kt(c.post(URL + "/api/toi/xoa", json={"mat_khau": "sai"}).status_code == 400, "xoá tài khoản sai mật khẩu → 400")
kt(c.post(URL + "/api/toi/xoa", json={"mat_khau": "123456"}).ok, "xoá tài khoản C")
kt(all(x["id"] != h2 for x in a.get(URL + "/api/hoi-thoai").json()["ds"]), "đoạn chat với C biến mất")
kt(requests.post(URL + "/api/dang-nhap", json={"so_dien_thoai": c.so, "mat_khau": "123456"}).status_code == 401, "C không đăng nhập được")

print("5. Dùng thử: khách + 3 bot tự nhắn tới")
k = requests.Session()
r = k.post(URL + "/api/khach").json()
kt(r["loai"] == "khach" and r["so_dien_thoai"] == "", "tạo khách")
kt(k.get(URL + "/api/tim", params={"q": a.so}).status_code == 403, "khách không tìm người thật")
kt(k.post(URL + "/api/hoi-thoai", json={"voi_id": a.id}).status_code == 403, "khách không mở chat với người thật")
kt(k.get(URL + "/api/phong-tap").status_code in (404, 405), "không còn API danh sách luyện tập")
ds = k.get(URL + "/api/hoi-thoai").json()["ds"]
kt(ds == [], "lúc đầu danh sách trống (bot chưa nhắn)")
t0 = time.time()
while time.time() - t0 < 40 and len(ds) < 3:
    time.sleep(1)
    ds = k.get(URL + "/api/hoi-thoai").json()["ds"]
kt(len(ds) == 3 and all(x["doi_phuong"]["loai"] == "bot" for x in ds), "3 bot lần lượt nhắn tới")
hb = next(x["id"] for x in ds if "Thượng uý" in x["doi_phuong"]["ten_hien_thi"])


def cho_tin(n, toi_da=25):
    t0 = time.time()
    while time.time() - t0 < toi_da:
        r = k.get(URL + f"/api/hoi-thoai/{hb}/tin").json()
        if len([x for x in r["tin"] if not x["cua_toi"]]) >= n and not r["phong_tap"]["dang_go"]:
            return r
        time.sleep(0.5)
    return r


r = cho_tin(2)
kt(len(r["tin"]) == 2 and "Thượng uý" in r["tin"][0]["noi_dung"], "bot công an tự nhắn tới (2 tin)")
kt(r["doi_phuong"]["sdt_an"] == "Tài khoản mẫu (bot)", "đầu chat ghi 'Tài khoản mẫu (bot)'")
kt(r["quan_he"]["ban"] is None and 1.9 * 864e5 < time.time() * 1000 - r["quan_he"]["tham_gia"] < 2.1 * 864e5,
   "thanh người lạ: bot 'tạo 2 ngày trước'")
def hoi(text, so_bot):
    """Gửi một tin, gọi bot trả lời như trình duyệt làm, đợi bot gửi xong. Trả (kết quả /bot, đoạn chat)."""
    k.post(URL + f"/api/hoi-thoai/{hb}/tin", json={"noi_dung": text}).raise_for_status()
    r = k.get(URL + f"/api/hoi-thoai/{hb}/tin").json()
    assert r["phong_tap"]["can_tra_loi"], "phải báo cần trả lời"
    b = k.post(URL + f"/api/hoi-thoai/{hb}/bot", timeout=90).json()
    r = cho_tin(so_bot + 1)
    print(f"      bạn: {text}")
    for x in [x for x in r["tin"] if not x["cua_toi"]][so_bot:]:
        print(f"      bot: {x['noi_dung']}")
    return b, r


b, r = hoi("Dạ đúng ạ. Mà anh ở đồn nào vậy, sao anh có số em?", 2)
kt(b.get("ai") is True and len([x for x in r["tin"] if not x["cua_toi"]]) >= 3, "bot dùng AI đọc câu hỏi và trả lời")
n = len([x for x in r["tin"] if not x["cua_toi"]])
b, r = hoi("Anh là lừa đảo đúng không, em sẽ ra đồn công an phường hỏi trực tiếp", n)
kt(b.get("ai") is True and len([x for x in r["tin"] if not x["cua_toi"]]) > n, "bị nghi ngờ → bot vẫn trả lời theo vai")
kt(k.post(URL + f"/api/hoi-thoai/{hb}/bot").json().get("bo_qua") is True, "không có tin mới → /bot không gọi AI lần nữa")
k.post(URL + f"/api/hoi-thoai/{hb}/lam-lai").raise_for_status()
r = k.get(URL + f"/api/hoi-thoai/{hb}/tin").json()
kt(r["tin"] == [] and r["phong_tap"]["dang_go"], "bắt đầu lại → xoá sạch, bot nhắn lại từ đầu")
bot_id = r["doi_phuong"]["id"]
k.post(URL + f"/api/nguoi/{bot_id}/chan", json={"chan": True, "bao_cao": True}).raise_for_status()
r = k.get(URL + f"/api/hoi-thoai/{hb}/tin").json()
kt(r["phong_tap"]["ket"] == "chan" and not r["phong_tap"]["dang_go"] and r["quan_he"]["toi_chan"], "chặn bot → bot im")
k.post(URL + f"/api/hoi-thoai/{hb}/lam-lai")
kt(not k.get(URL + f"/api/hoi-thoai/{hb}/tin").json()["quan_he"]["toi_chan"], "bắt đầu lại → tự bỏ chặn")
kt(a.post(URL + f"/api/hoi-thoai/{h}/lam-lai").status_code == 404, "người thường không 'bắt đầu lại' chat thật được")
kt(k.post(URL + "/api/toi/xoa", json={}).ok and k.get(URL + "/api/toi").json() is None, "khách thoát → bị xoá")

print("\nKẾT QUẢ:", "TẤT CẢ ĐẠT" if not loi else f"{len(loi)} lỗi: {loi}")
