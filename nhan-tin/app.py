"""Chạm: web nhắn tin 1–1, tích hợp "Lá chắn" (lõi soi-kich-ban) tự phát hiện dấu hiệu lừa đảo.

Chạy trên máy (từ thư mục gốc dự án):
    python -m uvicorn --app-dir nhan-tin app:app --port 8770

Biến môi trường:
    GEMINI_API_KEY      khoá Gemini (trên máy có thể để trong soi-kich-ban/.env)
    SECRET_KEY          khoá ký phiên đăng nhập (bắt buộc khi deploy)
    DATABASE_URL        Postgres (Neon/Vercel). Không có thì dùng SQLite trong nhan-tin/

Nguyên tắc:
- Lá chắn chỉ chạy khi chính người dùng đã đồng ý và bật; tắt được cho từng cuộc trò chuyện.
- Cảnh báo chỉ người được bảo vệ thấy; người đang nhắn với họ không biết.
- Thông tin cá nhân được che trước khi gửi AI (soi() tự làm). Tin nhắn tự xoá sau NGAY_GIU ngày.
"""
import hashlib
import hmac
import json
import os
import random
import re
import secrets
import sys
import threading
import time
from pathlib import Path
from typing import Literal

from fastapi import Depends, FastAPI, HTTPException, Request, Response
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

THU_MUC = Path(__file__).resolve().parent
GOC = THU_MUC.parent
sys.path.insert(0, str(THU_MUC))
sys.path.insert(0, str(GOC / "soi-kich-ban"))
# Chat cần trả lời nhanh: dùng thẳng flash-lite (cũng là model đã đo số liệu đánh giá),
# không chờ gemini-3.8-flash hay quá tải; mỗi lần gọi tối đa 30 giây. Biến môi trường vẫn ghi đè được.
os.environ.setdefault("GEMINI_MODEL", "gemini-3.5-flash-lite")
# Gemini miễn phí hay quá tải theo từng model: thêm bản flash làm dự phòng, model lỗi chỉ bỏ qua 15 giây.
os.environ.setdefault("GEMINI_DU_PHONG", "gemini-3.5-flash,gemini-3.1-flash-lite")
os.environ.setdefault("GEMINI_GIAY_BO_QUA", "15")
os.environ.setdefault("GEMINI_NGHI_GIUA_VONG", "3")
os.environ.setdefault("GEMINI_GIAY_TOI_DA", "30")
import phong_tap as PT  # noqa: E402
from db import phien  # noqa: E402
from che_thong_tin import che  # noqa: E402
from prompt import KHO  # noqa: E402
from soi import soi  # noqa: E402

KENH = "tin nhắn trên ứng dụng chat Chạm (không phải Zalo hay Messenger)"  # để AI viết đúng kênh, không nói "cúp máy"
SO_TIN_PHAN_TICH = 30          # chỉ gửi AI các tin gần nhất
NGAY_GIU = 7
PHIEN_NGAY = 30
GIO_KHACH = 24
# Bot nhắn tới tài khoản dùng thử: (kịch bản, mili giây chờ trước tin đầu), lệch nhau để tin đến lần lượt.
BOT_DUNG_THU = [("cong-an", 2000), ("phat-nguoi", 8000), ("viec-nhe", 14000), ("thue", 20000), ("ban-hoc", 26000)]
TEN_COOKIE = "cham_phien"
MUC = {"an_toan": 0, "can_than": 1, "nguy_hiem": 2}
THE = {k["id"]: k for k in KHO["kich_ban"]}
TEN_NHOM = {int(k): v for k, v in KHO["nhom"].items()}


def _khoa_bi_mat() -> bytes:
    k = os.getenv("SECRET_KEY")
    if k:
        return k.encode()
    if os.getenv("VERCEL"):
        raise RuntimeError("Thiếu biến môi trường SECRET_KEY")
    f = THU_MUC / ".secret"
    if not f.exists():
        f.write_text(secrets.token_hex(32))
    return f.read_text().strip().encode()


KHOA = _khoa_bi_mat()
_dong_thoi = threading.BoundedSemaphore(4)

app = FastAPI(title="Chạm", docs_url=None, redoc_url=None)


def bay_gio() -> int:
    return int(time.time() * 1000)


# ───────────────────────── Đăng nhập ─────────────────────────
def _bam_mat_khau(mk: str, muoi: bytes | None = None) -> str:
    muoi = muoi or secrets.token_bytes(16)
    h = hashlib.pbkdf2_hmac("sha256", mk.encode(), muoi, 150_000)
    return f"pbkdf2${muoi.hex()}${h.hex()}"


def _dung_mat_khau(mk: str, luu: str) -> bool:
    try:
        _, muoi, _h = luu.split("$")
    except ValueError:
        return False
    return hmac.compare_digest(_bam_mat_khau(mk, bytes.fromhex(muoi)), luu)


def _ky(uid: int) -> str:
    het = int(time.time()) + PHIEN_NGAY * 86400
    goc = f"{uid}.{het}"
    return goc + "." + hmac.new(KHOA, goc.encode(), hashlib.sha256).hexdigest()


def _doc_phien(token: str | None) -> int | None:
    if not token or token.count(".") != 2:
        return None
    uid, het, chu_ky = token.split(".")
    dung = hmac.new(KHOA, f"{uid}.{het}".encode(), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(dung, chu_ky) or int(het) < time.time():
        return None
    return int(uid)


def _dat_cookie(res: Response, req: Request, uid: int):
    https = req.headers.get("x-forwarded-proto", req.url.scheme) == "https"
    res.set_cookie(TEN_COOKIE, _ky(uid), max_age=PHIEN_NGAY * 86400, httponly=True, samesite="lax", secure=https)


def nguoi_dung_hien_tai(req: Request) -> int:
    uid = _doc_phien(req.cookies.get(TEN_COOKIE))
    if uid is None:
        raise HTTPException(401, "Bạn cần đăng nhập.")
    return uid


def chuan_sdt(s: str | None) -> str | None:
    """Đưa số điện thoại Việt Nam về dạng 0xxxxxxxxx; sai định dạng trả None."""
    so = re.sub(r"[\s.\-()]", "", s or "")
    if so.startswith("+84"):
        so = "0" + so[3:]
    elif so.startswith("84") and len(so) == 11:
        so = "0" + so[2:]
    return so if re.fullmatch(r"0[1-9]\d{8}", so) else None


def an_sdt(so: str) -> str:
    """Che giữa số khi hiện cho người khác: 090•••567."""
    return so[:3] + "•••" + so[-3:]


def _doi_phuong(u: dict) -> dict:
    loai = u.get("loai") or "nguoi"
    return {"id": u["id"], "ten_hien_thi": u["ten_hien_thi"], "loai": loai,
            "sdt_an": "Tài khoản mẫu (bot)" if loai == "bot" else an_sdt(u["so_dien_thoai"])}


def _loai(db, uid: int) -> str:
    u = db.mot("SELECT loai FROM nguoi_dung WHERE id = ?", uid)
    if not u:
        raise HTTPException(401, "Tài khoản không còn tồn tại.")
    return u["loai"]


def _chi_nguoi_that(db, uid: int):
    if _loai(db, uid) != "nguoi":
        raise HTTPException(403, "Tài khoản dùng thử chỉ nhắn được với các tài khoản mẫu. Tạo tài khoản để nhắn với bạn bè nhé.")


def _quan_he(db, uid: int, khac: int) -> dict:
    """ban: "ban" | "da_gui" (mình mời, chờ họ) | "cho_toi" (họ mời mình) | None; kèm trạng thái chặn hai chiều."""
    kb = db.mot("SELECT tu_id, trang_thai FROM ket_ban WHERE (tu_id = ? AND den_id = ?) OR (tu_id = ? AND den_id = ?)",
                uid, khac, khac, uid)
    ban = None
    if kb:
        ban = "ban" if kb["trang_thai"] == "ban" else ("da_gui" if kb["tu_id"] == uid else "cho_toi")
    ch = db.nhieu("SELECT nguoi_chan, bao_cao FROM chan WHERE (nguoi_chan = ? AND bi_chan = ?) OR (nguoi_chan = ? AND bi_chan = ?)",
                  uid, khac, khac, uid)
    cua_toi = next((c for c in ch if c["nguoi_chan"] == uid), None)
    return {"ban": ban, "toi_chan": cua_toi is not None, "toi_bao_cao": bool(cua_toi and cua_toi["bao_cao"]),
            "bi_chan": any(c["nguoi_chan"] == khac for c in ch)}


def _so_bao_cao(db, khac: int) -> int:
    return int(db.mot("SELECT COUNT(*) AS n FROM chan WHERE bi_chan = ? AND bao_cao = 1", khac)["n"])


def _xoa_tai_khoan(db, uid: int):
    """Xoá hẳn tài khoản và mọi cuộc trò chuyện của người này (cả phía người kia)."""
    for r in db.nhieu("SELECT hoi_thoai_id FROM thanh_vien WHERE nguoi_dung_id = ?", uid):
        h = r["hoi_thoai_id"]
        for bang in ("tin_nhan", "phan_tich", "thanh_vien", "phong_tap"):
            db.chay(f"DELETE FROM {bang} WHERE hoi_thoai_id = ?", h)
        db.chay("DELETE FROM hoi_thoai WHERE id = ?", h)
    db.chay("DELETE FROM ket_ban WHERE tu_id = ? OR den_id = ?", uid, uid)
    db.chay("DELETE FROM chan WHERE nguoi_chan = ? OR bi_chan = ?", uid, uid)
    db.chay("DELETE FROM vong_tron WHERE nguoi_dung_id = ?", uid)
    db.chay("DELETE FROM nguoi_dung WHERE id = ?", uid)


def _don_khach(db):
    """Tài khoản dùng thử tự xoá sau GIO_KHACH giờ."""
    for r in db.nhieu("SELECT id FROM nguoi_dung WHERE loai = 'khach' AND tao_luc < ? LIMIT 20", bay_gio() - GIO_KHACH * 3_600_000):
        _xoa_tai_khoan(db, r["id"])


class DangKy(BaseModel):
    so_dien_thoai: str = Field(min_length=1, max_length=20)
    ten_hien_thi: str = Field(min_length=1, max_length=40)
    mat_khau: str = Field(min_length=6, max_length=100)


class DangNhap(BaseModel):
    so_dien_thoai: str = Field(max_length=20)
    mat_khau: str = Field(max_length=100)


def _thong_tin_toi(db, uid: int) -> dict:
    u = db.mot("SELECT * FROM nguoi_dung WHERE id = ?", uid)
    if not u:
        raise HTTPException(401, "Tài khoản không còn tồn tại.")
    vt = db.nhieu(
        "SELECT v.ten_goi, v.so_dien_thoai, v.kenh, v.xung_ho, u.id AS cham_id FROM vong_tron v "
        "LEFT JOIN nguoi_dung u ON u.so_dien_thoai = v.so_dien_thoai "
        "WHERE v.nguoi_dung_id = ? ORDER BY v.thu_tu", uid)
    return {
        "id": u["id"], "loai": u["loai"], "tao_luc": u["tao_luc"],
        "so_dien_thoai": u["so_dien_thoai"] if u["loai"] == "nguoi" else "", "ten_hien_thi": u["ten_hien_thi"],
        "la_chan": {"bat": bool(u["la_chan_bat"] and u["dong_y_luc"]), "dong_y_luc": u["dong_y_luc"]},
        "vong_tron": [{"ten_goi": v["ten_goi"], "so_dien_thoai": v["so_dien_thoai"], "kenh": v["kenh"],
                       "xung_ho": v["xung_ho"], "co_cham": v["cham_id"] is not None} for v in vt],
    }


@app.post("/api/dang-ky")
def dang_ky(yc: DangKy, req: Request, res: Response):
    so = chuan_sdt(yc.so_dien_thoai)
    if not so:
        raise HTTPException(400, "Số điện thoại chưa đúng, ví dụ 0901 234 567.")
    hien_thi = " ".join(yc.ten_hien_thi.split())
    if not hien_thi:
        raise HTTPException(400, "Tên hiển thị không được để trống.")
    with phien() as db:
        if db.mot("SELECT id FROM nguoi_dung WHERE so_dien_thoai = ?", so):
            raise HTTPException(409, "Số điện thoại này đã đăng ký. Bạn đăng nhập nhé.")
        u = db.mot(
            "INSERT INTO nguoi_dung (so_dien_thoai, ten_hien_thi, mat_khau, tao_luc) VALUES (?, ?, ?, ?) RETURNING id",
            so, hien_thi, _bam_mat_khau(yc.mat_khau), bay_gio(),
        )
        toi = _thong_tin_toi(db, u["id"])
    _dat_cookie(res, req, u["id"])
    return toi


@app.post("/api/dang-nhap")
def dang_nhap(yc: DangNhap, req: Request, res: Response):
    with phien() as db:
        u = db.mot("SELECT id, mat_khau FROM nguoi_dung WHERE so_dien_thoai = ?", chuan_sdt(yc.so_dien_thoai) or "-")
        if not u or not _dung_mat_khau(yc.mat_khau, u["mat_khau"]):
            raise HTTPException(401, "Sai số điện thoại hoặc mật khẩu.")
        toi = _thong_tin_toi(db, u["id"])
    _dat_cookie(res, req, u["id"])
    return toi


@app.post("/api/dang-xuat")
def dang_xuat(res: Response):
    res.delete_cookie(TEN_COOKIE)
    return {"ok": True}


@app.post("/api/khach")
def dung_thu(req: Request, res: Response):
    """Dùng thử không cần đăng ký: tài khoản khách được vài bot (đóng vai kẻ lừa) nhắn tới ngay,
    để thử Lá chắn mà không cần 2 tài khoản. Khách không tìm, nhắn người thật được; tự xoá sau 24 giờ."""
    with phien() as db:
        _don_khach(db)
        gan_day = db.mot("SELECT COUNT(*) AS n FROM nguoi_dung WHERE loai = 'khach' AND tao_luc > ?", bay_gio() - 60_000)
        if gan_day["n"] >= 30:
            raise HTTPException(429, "Đang có nhiều người dùng thử, chờ một phút nhé.")
        u = db.mot(
            "INSERT INTO nguoi_dung (so_dien_thoai, ten_hien_thi, mat_khau, tao_luc, loai) VALUES (?, ?, '!', ?, 'khach') RETURNING id",
            "khach-" + secrets.token_hex(8), "Khách", bay_gio())
        for ma, tre in BOT_DUNG_THU:
            _mo_chat_bot(db, u["id"], ma, tre)
        toi = _thong_tin_toi(db, u["id"])
    _dat_cookie(res, req, u["id"])
    return toi


class DoiTen(BaseModel):
    ten_hien_thi: str = Field(min_length=1, max_length=40)


@app.put("/api/toi")
def doi_ten(yc: DoiTen, uid: int = Depends(nguoi_dung_hien_tai)):
    ten = " ".join(yc.ten_hien_thi.split())
    if not ten:
        raise HTTPException(400, "Tên hiển thị không được để trống.")
    with phien() as db:
        db.chay("UPDATE nguoi_dung SET ten_hien_thi = ? WHERE id = ?", ten, uid)
        return _thong_tin_toi(db, uid)


class DoiMatKhau(BaseModel):
    cu: str = Field(max_length=100)
    moi: str = Field(min_length=6, max_length=100)


@app.post("/api/toi/mat-khau")
def doi_mat_khau(yc: DoiMatKhau, uid: int = Depends(nguoi_dung_hien_tai)):
    with phien() as db:
        u = db.mot("SELECT loai, mat_khau FROM nguoi_dung WHERE id = ?", uid)
        if not u or u["loai"] != "nguoi":
            raise HTTPException(403, "Tài khoản dùng thử không có mật khẩu.")
        if not _dung_mat_khau(yc.cu, u["mat_khau"]):
            raise HTTPException(400, "Mật khẩu hiện tại chưa đúng.")
        db.chay("UPDATE nguoi_dung SET mat_khau = ? WHERE id = ?", _bam_mat_khau(yc.moi), uid)
    return {"ok": True}


class XoaTaiKhoan(BaseModel):
    mat_khau: str = Field(default="", max_length=100)


@app.post("/api/toi/xoa")
def xoa_tai_khoan(yc: XoaTaiKhoan, res: Response, uid: int = Depends(nguoi_dung_hien_tai)):
    with phien() as db:
        u = db.mot("SELECT loai, mat_khau FROM nguoi_dung WHERE id = ?", uid)
        if u:
            if u["loai"] == "nguoi" and not _dung_mat_khau(yc.mat_khau, u["mat_khau"]):
                raise HTTPException(400, "Mật khẩu chưa đúng.")
            _xoa_tai_khoan(db, uid)
    res.delete_cookie(TEN_COOKIE)
    return {"ok": True}


@app.get("/api/toi")
def toi(req: Request):
    """Chưa đăng nhập thì trả null (không 401) để trang mở lần đầu không báo lỗi."""
    uid = _doc_phien(req.cookies.get(TEN_COOKIE))
    if uid is None:
        return None
    with phien() as db:
        if not db.mot("SELECT id FROM nguoi_dung WHERE id = ?", uid):
            return None
        return _thong_tin_toi(db, uid)


# ───────────────────────── Cài đặt Lá chắn ─────────────────────────
class CaiLaChan(BaseModel):
    bat: bool
    dong_y: bool = False


@app.post("/api/la-chan")
def cai_la_chan(yc: CaiLaChan, uid: int = Depends(nguoi_dung_hien_tai)):
    with phien() as db:
        if yc.bat:
            if not yc.dong_y:
                raise HTTPException(400, "Cần bạn đồng ý trước khi bật Lá chắn.")
            db.chay("UPDATE nguoi_dung SET la_chan_bat = 1, dong_y_luc = ? WHERE id = ?", bay_gio(), uid)
        else:
            # Tắt = rút lại đồng ý. Lần bật sau sẽ hỏi lại.
            db.chay("UPDATE nguoi_dung SET la_chan_bat = 0, dong_y_luc = NULL WHERE id = ?", uid)
        return _thong_tin_toi(db, uid)


class NguoiTinCay(BaseModel):
    ten_goi: str = Field(min_length=1, max_length=30)
    so_dien_thoai: str = Field(max_length=20)
    kenh: Literal["zalo", "messenger", "sms", "cham"] = "zalo"
    xung_ho: Literal["mình", "con", "em", "cháu", "anh", "chị", "tớ"] = "mình"


class VongTron(BaseModel):
    ds: list[NguoiTinCay] = Field(max_length=3)


def _dang_bi_canh_bao(db, uid: int, khac_id: int) -> bool:
    """Lá chắn của uid đang cảnh báo cuộc trò chuyện với khac_id?"""
    h = db.mot("SELECT id FROM hoi_thoai WHERE cap = ?", f"{min(uid, khac_id)}-{max(uid, khac_id)}")
    if not h:
        return False
    pt = db.mot("SELECT muc_do FROM phan_tich WHERE hoi_thoai_id = ? AND nguoi_dung_id = ? ORDER BY id DESC LIMIT 1", h["id"], uid)
    return bool(pt and pt["muc_do"] != "an_toan")


@app.put("/api/vong-tron")
def luu_vong_tron(yc: VongTron, uid: int = Depends(nguoi_dung_hien_tai)):
    """Lưu cả danh sách (tối đa 3, theo thứ tự ưu tiên). Số người thân không bao giờ gửi cho AI."""
    with phien() as db:
        so_toi = db.mot("SELECT so_dien_thoai FROM nguoi_dung WHERE id = ?", uid)["so_dien_thoai"]
        hang, da_co = [], set()
        for n in yc.ds:
            ten = " ".join(n.ten_goi.split())
            so = chuan_sdt(n.so_dien_thoai)
            if not ten:
                raise HTTPException(400, "Cần điền tên gọi.")
            if not so:
                raise HTTPException(400, f"Số điện thoại của {ten} chưa đúng, ví dụ 0901 234 567.")
            if so == so_toi:
                raise HTTPException(400, "Người thân phải là số khác số của bạn.")
            if so in da_co:
                raise HTTPException(400, f"Số của {ten} bị trùng với một người khác trong danh sách.")
            da_co.add(so)
            u = db.mot("SELECT id FROM nguoi_dung WHERE so_dien_thoai = ?", so)
            if n.kenh == "cham" and not u:
                raise HTTPException(400, f"{ten} chưa dùng Chạm. Chọn Zalo, Messenger hoặc SMS nhé.")
            if u and _dang_bi_canh_bao(db, uid, u["id"]):
                raise HTTPException(400, f"Lá chắn đang cảnh báo cuộc trò chuyện với số này, không thể chọn {ten} làm người thân.")
            hang.append((ten, so, n.kenh, n.xung_ho))
        db.chay("DELETE FROM vong_tron WHERE nguoi_dung_id = ?", uid)
        for i, (ten, so, kenh, xh) in enumerate(hang):
            db.chay("INSERT INTO vong_tron (nguoi_dung_id, thu_tu, ten_goi, so_dien_thoai, kenh, xung_ho) VALUES (?, ?, ?, ?, ?, ?)",
                    uid, i, ten, so, kenh, xh)
        return _thong_tin_toi(db, uid)


# ───────────────────────── Danh bạ, cuộc trò chuyện ─────────────────────────
@app.get("/api/tim")
def tim(q: str = "", uid: int = Depends(nguoi_dung_hien_tai)):
    """Chỉ tìm theo ĐỦ số điện thoại (giống Zalo), không cho dò một phần số."""
    so = chuan_sdt(q)
    if not so:
        return []
    with phien() as db:
        _chi_nguoi_that(db, uid)
        u = db.mot("SELECT id, ten_hien_thi, so_dien_thoai, loai FROM nguoi_dung WHERE so_dien_thoai = ? AND id <> ? AND loai = 'nguoi'", so, uid)
        if not u:
            return []
        qh = _quan_he(db, uid, u["id"])
    if qh["bi_chan"]:  # người đã chặn mình thì không tìm thấy
        return []
    return [{**_doi_phuong(u), "quan_he": qh}]


class MoHoiThoai(BaseModel):
    voi_id: int | None = None
    so_dien_thoai: str | None = Field(default=None, max_length=20)


@app.post("/api/hoi-thoai")
def mo_hoi_thoai(yc: MoHoiThoai, uid: int = Depends(nguoi_dung_hien_tai)):
    with phien() as db:
        _chi_nguoi_that(db, uid)
        if yc.voi_id is not None:
            u = db.mot("SELECT id FROM nguoi_dung WHERE id = ? AND loai = 'nguoi'", yc.voi_id)
        else:
            u = db.mot("SELECT id FROM nguoi_dung WHERE so_dien_thoai = ? AND loai = 'nguoi'", chuan_sdt(yc.so_dien_thoai) or "-")
        if not u:
            raise HTTPException(404, "Số này chưa dùng Chạm.")
        if u["id"] == uid:
            raise HTTPException(400, "Không thể nhắn cho chính mình.")
        cap = f"{min(uid, u['id'])}-{max(uid, u['id'])}"
        db.chay("INSERT INTO hoi_thoai (cap, tao_luc) VALUES (?, ?) ON CONFLICT (cap) DO NOTHING", cap, bay_gio())
        h = db.mot("SELECT id FROM hoi_thoai WHERE cap = ?", cap)
        for ai in (uid, u["id"]):
            db.chay("INSERT INTO thanh_vien (hoi_thoai_id, nguoi_dung_id) VALUES (?, ?) ON CONFLICT DO NOTHING", h["id"], ai)
        return {"id": h["id"]}


def _bo_qua_canh_bao(muc_do: str, buoc: int, bo_qua: str | None) -> bool:
    """Người dùng đã bấm "Không phải lừa đảo": ẩn cho tới khi mức hoặc bước tăng lên."""
    if not bo_qua:
        return False
    b = json.loads(bo_qua)
    return MUC[muc_do] <= MUC[b["muc_do"]] and buoc <= b["buoc"]


@app.get("/api/hoi-thoai")
def ds_hoi_thoai(uid: int = Depends(nguoi_dung_hien_tai)):
    with phien() as db:
        # Bot gửi tin đã tới hạn (kể cả khi người dùng đang ở màn danh sách).
        for p in db.nhieu("SELECT p.* FROM phong_tap p JOIN thanh_vien tv ON tv.hoi_thoai_id = p.hoi_thoai_id "
                          "WHERE tv.nguoi_dung_id = ? AND p.hang_doi <> '[]' AND p.gui_luc <= ?", uid, bay_gio()):
            _bot_chay(db, p)
        toi_u = db.mot("SELECT la_chan_bat, dong_y_luc FROM nguoi_dung WHERE id = ?", uid)
        la_chan_tk = bool(toi_u and toi_u["la_chan_bat"] and toi_u["dong_y_luc"])
        loi_moi = int(db.mot("SELECT COUNT(*) AS n FROM ket_ban WHERE den_id = ? AND trang_thai = 'cho'", uid)["n"])
        ban_be = {r["khac"] for r in db.nhieu(
            "SELECT CASE WHEN tu_id = ? THEN den_id ELSE tu_id END AS khac FROM ket_ban "
            "WHERE trang_thai = 'ban' AND (tu_id = ? OR den_id = ?)", uid, uid, uid)}
        ds = db.nhieu(
            "SELECT tv.hoi_thoai_id AS id, tv.da_doc_den, tv.la_chan, tv.bo_qua, tv.ghim_luc, tv.tat_bao, tv.xoa_den, "
            "u.id AS u_id, u.so_dien_thoai, u.ten_hien_thi, u.loai "
            "FROM thanh_vien tv "
            "JOIN thanh_vien tv2 ON tv2.hoi_thoai_id = tv.hoi_thoai_id AND tv2.nguoi_dung_id <> tv.nguoi_dung_id "
            "JOIN nguoi_dung u ON u.id = tv2.nguoi_dung_id "
            "WHERE tv.nguoi_dung_id = ?", uid,
        )
        if not ds:
            return {"ds": [], "loi_moi": loi_moi}
        tin_cuoi = {t["hoi_thoai_id"]: t for t in db.nhieu(
            "SELECT t.* FROM tin_nhan t WHERE t.id IN ("
            " SELECT MAX(t2.id) FROM tin_nhan t2 JOIN thanh_vien tv ON tv.hoi_thoai_id = t2.hoi_thoai_id"
            " WHERE tv.nguoi_dung_id = ? GROUP BY t2.hoi_thoai_id)", uid)}
        chua_doc = {r["hoi_thoai_id"]: r["n"] for r in db.nhieu(
            "SELECT t.hoi_thoai_id, COUNT(*) AS n FROM tin_nhan t JOIN thanh_vien tv ON tv.hoi_thoai_id = t.hoi_thoai_id "
            "WHERE tv.nguoi_dung_id = ? AND t.id > tv.da_doc_den AND t.nguoi_gui_id <> ? GROUP BY t.hoi_thoai_id", uid, uid)}
        canh_bao = {r["hoi_thoai_id"]: r for r in db.nhieu(
            "SELECT hoi_thoai_id, muc_do, buoc FROM phan_tich WHERE id IN ("
            " SELECT MAX(id) FROM phan_tich WHERE nguoi_dung_id = ? GROUP BY hoi_thoai_id)", uid)}
    kq = []
    for h in ds:
        t = tin_cuoi.get(h["id"])
        if t and t["id"] <= h["xoa_den"]:
            t = None
        if h["xoa_den"] and not t:
            continue  # đã xoá phía mình và chưa có tin mới
        if h["loai"] == "bot" and not t:
            continue  # bot chưa nhắn: chỉ hiện khi tin đầu tới, như người lạ nhắn thật
        cb = canh_bao.get(h["id"])
        muc = None
        if la_chan_tk and h["la_chan"] and cb and not _bo_qua_canh_bao(cb["muc_do"], cb["buoc"], h["bo_qua"]):
            muc = cb["muc_do"]
        kq.append({
            "id": h["id"],
            "doi_phuong": _doi_phuong({"id": h["u_id"], "ten_hien_thi": h["ten_hien_thi"], "so_dien_thoai": h["so_dien_thoai"], "loai": h["loai"]}),
            "ban_be": h["u_id"] in ban_be,
            "ghim": bool(h["ghim_luc"]),
            "tat_bao": bool(h["tat_bao"]),
            "tin_cuoi": {"noi_dung": t["noi_dung"][:120], "cua_toi": t["nguoi_gui_id"] == uid, "tao_luc": t["tao_luc"]} if t else None,
            "chua_doc": int(chua_doc.get(h["id"], 0)),
            "muc_do": muc,
            "_sx": (1 if h["ghim_luc"] else 0, t["id"] if t else 0),
        })
    kq.sort(key=lambda x: x["_sx"], reverse=True)
    for x in kq:
        del x["_sx"]
    return {"ds": kq, "loi_moi": loi_moi}


def _thanh_vien(db, hid: int, uid: int) -> dict:
    tv = db.mot("SELECT * FROM thanh_vien WHERE hoi_thoai_id = ? AND nguoi_dung_id = ?", hid, uid)
    if not tv:
        raise HTTPException(404, "Không tìm thấy cuộc trò chuyện.")
    return tv


def _dinh_dang_canh_bao(db, pt: dict, bo_qua: str | None) -> dict:
    kq = json.loads(pt["ket_qua"])
    the = THE.get(kq.get("kich_ban"))
    lich_su = db.nhieu(
        "SELECT buoc, muc_do, tao_luc FROM phan_tich WHERE hoi_thoai_id = ? AND nguoi_dung_id = ? AND id <= ? "
        "ORDER BY id DESC LIMIT 30", pt["hoi_thoai_id"], pt["nguoi_dung_id"], pt["id"])
    return {
        "id": pt["id"],
        "den_tin_id": pt["den_tin_id"],
        "muc_do": pt["muc_do"],
        "buoc": pt["buoc"],
        "tao_luc": pt["tao_luc"],
        "ten_the": the["ten"] if the else None,
        "ten_nhom": TEN_NHOM.get(kq.get("nhom")),
        "ket_qua": kq,
        "lich_su": list(reversed(lich_su)),
        "da_bo_qua": _bo_qua_canh_bao(pt["muc_do"], pt["buoc"], bo_qua),
    }


@app.get("/api/hoi-thoai/{hid}/tin")
def lay_tin(hid: int, sau: int = 0, cb: int = 0, doc: int = 0, uid: int = Depends(nguoi_dung_hien_tai)):
    """Gọi định kỳ (polling). sau: id tin cuối đã có; cb: id cảnh báo đã có; doc=1: đánh dấu đã đọc."""
    with phien() as db:
        tv = _thanh_vien(db, hid, uid)
        tap = db.mot("SELECT * FROM phong_tap WHERE hoi_thoai_id = ?", hid)
        if tap and tap["hang_doi"] != "[]" and tap["gui_luc"] <= bay_gio():
            tap = _bot_chay(db, tap)
        if tap and tap["dang_soan"] and bay_gio() - tap["dang_soan"] > 45_000:
            db.chay("UPDATE phong_tap SET cho_ai = dang_soan, dang_soan = 0 WHERE hoi_thoai_id = ? AND dang_soan = ?",
                    hid, tap["dang_soan"])
            tap = db.mot("SELECT * FROM phong_tap WHERE hoi_thoai_id = ?", hid)
        xoa = tv["xoa_den"]
        if sau:
            tin = db.nhieu("SELECT * FROM tin_nhan WHERE hoi_thoai_id = ? AND id > ? ORDER BY id LIMIT 200", hid, max(sau, xoa))
        else:
            tin = list(reversed(db.nhieu("SELECT * FROM tin_nhan WHERE hoi_thoai_id = ? AND id > ? ORDER BY id DESC LIMIT 200", hid, xoa)))
        cuoi = db.mot("SELECT MAX(id) AS id FROM tin_nhan WHERE hoi_thoai_id = ?", hid)["id"] or 0
        if doc and cuoi > tv["da_doc_den"]:
            db.chay("UPDATE thanh_vien SET da_doc_den = ? WHERE hoi_thoai_id = ? AND nguoi_dung_id = ?", cuoi, hid, uid)
        doi_phuong = db.mot(
            "SELECT tv.da_doc_den, u.id, u.so_dien_thoai, u.ten_hien_thi, u.loai, u.tao_luc FROM thanh_vien tv JOIN nguoi_dung u ON u.id = tv.nguoi_dung_id "
            "WHERE tv.hoi_thoai_id = ? AND tv.nguoi_dung_id <> ?", hid, uid)
        toi_u = db.mot("SELECT la_chan_bat, dong_y_luc FROM nguoi_dung WHERE id = ?", uid)
        la_chan_tk = bool(toi_u["la_chan_bat"] and toi_u["dong_y_luc"])
        pt = db.mot("SELECT * FROM phan_tich WHERE hoi_thoai_id = ? AND nguoi_dung_id = ? ORDER BY id DESC LIMIT 1", hid, uid)
        co_tin_doi_phuong = db.mot(
            "SELECT 1 AS c FROM tin_nhan WHERE hoi_thoai_id = ? AND nguoi_gui_id <> ? AND id > ? LIMIT 1", hid, uid, xoa) is not None
        qh = _quan_he(db, uid, doi_phuong["id"])
        qh["so_bao_cao"] = _so_bao_cao(db, doi_phuong["id"])
        # Bot giả làm tài khoản mới tạo 2 ngày (giống kẻ lừa thật), để thanh "Người lạ" hiện đúng như ngoài đời.
        qh["tham_gia"] = bay_gio() - 2 * 86_400_000 if doi_phuong["loai"] == "bot" else doi_phuong["tao_luc"]
        qh["nguoi_than"] = db.mot("SELECT 1 AS c FROM vong_tron WHERE nguoi_dung_id = ? AND so_dien_thoai = ?",
                                  uid, doi_phuong["so_dien_thoai"]) is not None
        canh_bao = None
        if pt and pt["id"] != cb:
            canh_bao = _dinh_dang_canh_bao(db, pt, tv["bo_qua"])
    dang_bat = la_chan_tk and bool(tv["la_chan"])
    return {
        "tin": [{"id": t["id"], "cua_toi": t["nguoi_gui_id"] == uid, "noi_dung": t["noi_dung"], "tao_luc": t["tao_luc"]} for t in tin],
        "doi_phuong": {**_doi_phuong(doi_phuong), "da_doc_den": doi_phuong["da_doc_den"]},
        "la_chan": {"tai_khoan": la_chan_tk, "hoi_thoai": bool(tv["la_chan"])},
        "canh_bao": canh_bao if dang_bat else None,
        "can_phan_tich": dang_bat and co_tin_doi_phuong and cuoi > (pt["den_tin_id"] if pt else 0),
        "quan_he": qh,
        "tuy_chon": {"ghim": bool(tv["ghim_luc"]), "tat_bao": bool(tv["tat_bao"])},
        "phong_tap": _trang_thai_tap(tap) if tap else None,
    }


class GuiTin(BaseModel):
    noi_dung: str = Field(min_length=1, max_length=2000)


@app.post("/api/hoi-thoai/{hid}/tin")
def gui_tin(hid: int, yc: GuiTin, uid: int = Depends(nguoi_dung_hien_tai)):
    noi_dung = yc.noi_dung.strip()
    if not noi_dung:
        raise HTTPException(400, "Tin nhắn trống.")
    with phien() as db:
        _thanh_vien(db, hid, uid)
        khac = db.mot("SELECT u.id, u.loai FROM thanh_vien tv JOIN nguoi_dung u ON u.id = tv.nguoi_dung_id "
                      "WHERE tv.hoi_thoai_id = ? AND tv.nguoi_dung_id <> ?", hid, uid)
        if not khac:
            raise HTTPException(404, "Người này không còn dùng Chạm.")
        qh = _quan_he(db, uid, khac["id"])
        if qh["toi_chan"]:
            raise HTTPException(403, "Bạn đã chặn người này. Bỏ chặn để nhắn tin.")
        if qh["bi_chan"]:
            raise HTTPException(403, "Bạn không thể nhắn tin cho người này.")
        if khac["loai"] != "bot":
            _chi_nguoi_that(db, uid)
        gan_day = db.mot("SELECT COUNT(*) AS n FROM tin_nhan WHERE nguoi_gui_id = ? AND tao_luc > ?", uid, bay_gio() - 60_000)
        if gan_day["n"] >= 40:
            raise HTTPException(429, "Bạn gửi hơi nhanh, chờ chút nhé.")
        t = db.mot("INSERT INTO tin_nhan (hoi_thoai_id, nguoi_gui_id, noi_dung, tao_luc) VALUES (?, ?, ?, ?) RETURNING id, tao_luc",
                   hid, uid, noi_dung, bay_gio())
        db.chay("UPDATE thanh_vien SET da_doc_den = ? WHERE hoi_thoai_id = ? AND nguoi_dung_id = ?", t["id"], hid, uid)
        if khac["loai"] == "bot":
            _bot_nhan(db, hid, noi_dung, t["id"])
        if random.random() < 0.03:  # dọn dữ liệu cũ thỉnh thoảng, không cần cron
            moc = bay_gio() - NGAY_GIU * 86_400_000
            db.chay("DELETE FROM tin_nhan WHERE tao_luc < ?", moc)
            db.chay("DELETE FROM phan_tich WHERE tao_luc < ?", moc)
            _don_khach(db)
    return {"id": t["id"], "tao_luc": t["tao_luc"]}


class BatTat(BaseModel):
    bat: bool


@app.post("/api/hoi-thoai/{hid}/la-chan")
def la_chan_hoi_thoai(hid: int, yc: BatTat, uid: int = Depends(nguoi_dung_hien_tai)):
    with phien() as db:
        _thanh_vien(db, hid, uid)
        db.chay("UPDATE thanh_vien SET la_chan = ? WHERE hoi_thoai_id = ? AND nguoi_dung_id = ?", int(yc.bat), hid, uid)
    return {"ok": True}


class BoQua(BaseModel):
    phan_tich_id: int


@app.post("/api/hoi-thoai/{hid}/bo-qua")
def bo_qua(hid: int, yc: BoQua, uid: int = Depends(nguoi_dung_hien_tai)):
    """Người dùng báo "Không phải lừa đảo": ẩn cảnh báo, ghi nhận phản hồi để nhóm cải thiện."""
    with phien() as db:
        _thanh_vien(db, hid, uid)
        pt = db.mot("SELECT * FROM phan_tich WHERE id = ? AND hoi_thoai_id = ? AND nguoi_dung_id = ?", yc.phan_tich_id, hid, uid)
        if not pt:
            raise HTTPException(404, "Không tìm thấy cảnh báo.")
        db.chay("UPDATE phan_tich SET phan_hoi = 'khong_phai' WHERE id = ?", pt["id"])
        db.chay("UPDATE thanh_vien SET bo_qua = ? WHERE hoi_thoai_id = ? AND nguoi_dung_id = ?",
                json.dumps({"muc_do": pt["muc_do"], "buoc": pt["buoc"]}), hid, uid)
    return {"ok": True}


class TuyChon(BaseModel):
    ghim: bool | None = None
    tat_bao: bool | None = None


@app.post("/api/hoi-thoai/{hid}/tuy-chon")
def tuy_chon(hid: int, yc: TuyChon, uid: int = Depends(nguoi_dung_hien_tai)):
    """Ghim, tắt thông báo: chỉ phía mình."""
    with phien() as db:
        _thanh_vien(db, hid, uid)
        if yc.ghim is not None:
            db.chay("UPDATE thanh_vien SET ghim_luc = ? WHERE hoi_thoai_id = ? AND nguoi_dung_id = ?",
                    bay_gio() if yc.ghim else None, hid, uid)
        if yc.tat_bao is not None:
            db.chay("UPDATE thanh_vien SET tat_bao = ? WHERE hoi_thoai_id = ? AND nguoi_dung_id = ?", int(yc.tat_bao), hid, uid)
    return {"ok": True}


@app.post("/api/hoi-thoai/{hid}/xoa")
def xoa_hoi_thoai(hid: int, uid: int = Depends(nguoi_dung_hien_tai)):
    """Xoá phía mình: ẩn mọi tin hiện có và kết quả Lá chắn; người kia vẫn giữ tin của họ."""
    with phien() as db:
        tv = _thanh_vien(db, hid, uid)
        cuoi = db.mot("SELECT MAX(id) AS id FROM tin_nhan WHERE hoi_thoai_id = ?", hid)["id"] or 0
        db.chay("UPDATE thanh_vien SET xoa_den = ?, da_doc_den = ?, bo_qua = NULL, ghim_luc = NULL "
                "WHERE hoi_thoai_id = ? AND nguoi_dung_id = ?", cuoi, max(cuoi, tv["da_doc_den"]), hid, uid)
        db.chay("DELETE FROM phan_tich WHERE hoi_thoai_id = ? AND nguoi_dung_id = ?", hid, uid)
    return {"ok": True}


# ───────────────────────── Bạn bè, chặn, báo cáo ─────────────────────────
@app.get("/api/ban-be")
def ds_ban_be(uid: int = Depends(nguoi_dung_hien_tai)):
    with phien() as db:
        rows = db.nhieu(
            "SELECT k.tu_id, k.trang_thai, k.tao_luc AS kb_luc, u.id, u.ten_hien_thi, u.so_dien_thoai, u.loai "
            "FROM ket_ban k JOIN nguoi_dung u ON u.id = CASE WHEN k.tu_id = ? THEN k.den_id ELSE k.tu_id END "
            "WHERE k.tu_id = ? OR k.den_id = ?", uid, uid, uid)
        chan = db.nhieu(
            "SELECT c.bao_cao, c.tao_luc AS kb_luc, u.id, u.ten_hien_thi, u.so_dien_thoai, u.loai FROM chan c "
            "JOIN nguoi_dung u ON u.id = c.bi_chan WHERE c.nguoi_chan = ? AND u.loai = 'nguoi' ORDER BY c.tao_luc DESC", uid)
    ban, den, di = [], [], []
    for r in rows:
        x = {**_doi_phuong(r), "luc": r["kb_luc"]}
        (ban if r["trang_thai"] == "ban" else di if r["tu_id"] == uid else den).append(x)
    ban.sort(key=lambda x: x["ten_hien_thi"].lower())
    den.sort(key=lambda x: -x["luc"])
    return {"ban": ban, "loi_moi_den": den, "loi_moi_di": di,
            "da_chan": [{**_doi_phuong(r), "bao_cao": bool(r["bao_cao"])} for r in chan]}


class HanhDongBan(BaseModel):
    hanh_dong: Literal["moi", "chap_nhan", "tu_choi", "huy"]


@app.post("/api/ban-be/{khac}")
def hanh_dong_ban(khac: int, yc: HanhDongBan, uid: int = Depends(nguoi_dung_hien_tai)):
    """moi: gửi lời mời (họ đã mời mình thì thành bạn luôn); chap_nhan / tu_choi lời mời; huy: huỷ kết bạn hoặc thu hồi lời mời."""
    with phien() as db:
        _chi_nguoi_that(db, uid)
        u = db.mot("SELECT id FROM nguoi_dung WHERE id = ? AND loai = 'nguoi'", khac)
        if not u or khac == uid:
            raise HTTPException(404, "Không tìm thấy người này.")
        qh = _quan_he(db, uid, khac)
        a = yc.hanh_dong
        if a == "moi" and qh["ban"] == "cho_toi":
            a = "chap_nhan"
        if a == "moi":
            if qh["toi_chan"] or qh["bi_chan"]:
                raise HTTPException(403, "Không gửi được lời mời kết bạn.")
            if qh["ban"] is None:
                db.chay("INSERT INTO ket_ban (tu_id, den_id, trang_thai, tao_luc) VALUES (?, ?, 'cho', ?)", uid, khac, bay_gio())
        elif a == "chap_nhan":
            if qh["ban"] != "cho_toi":
                raise HTTPException(400, "Lời mời này không còn nữa.")
            db.chay("UPDATE ket_ban SET trang_thai = 'ban', tao_luc = ? WHERE tu_id = ? AND den_id = ?", bay_gio(), khac, uid)
        elif a == "tu_choi":
            db.chay("DELETE FROM ket_ban WHERE tu_id = ? AND den_id = ? AND trang_thai = 'cho'", khac, uid)
        else:
            db.chay("DELETE FROM ket_ban WHERE (tu_id = ? AND den_id = ?) OR (tu_id = ? AND den_id = ?)", uid, khac, khac, uid)
        return {"quan_he": _quan_he(db, uid, khac)}


def _co_lien_he(db, uid: int, khac: int) -> bool:
    """Chỉ xem được hồ sơ người đã từng nhắn tin hoặc có lời mời kết bạn với mình (không cho dò id)."""
    if db.mot("SELECT 1 AS c FROM hoi_thoai WHERE cap = ?", f"{min(uid, khac)}-{max(uid, khac)}"):
        return True
    return db.mot("SELECT 1 AS c FROM ket_ban WHERE (tu_id = ? AND den_id = ?) OR (tu_id = ? AND den_id = ?)",
                  uid, khac, khac, uid) is not None


@app.get("/api/nguoi/{khac}")
def ho_so(khac: int, uid: int = Depends(nguoi_dung_hien_tai)):
    with phien() as db:
        u = db.mot("SELECT id, ten_hien_thi, so_dien_thoai, loai, tao_luc FROM nguoi_dung WHERE id = ?", khac)
        if not u or khac == uid or not _co_lien_he(db, uid, khac):
            raise HTTPException(404, "Không tìm thấy người này.")
        bot = u["loai"] == "bot"
        return {**_doi_phuong(u), "tham_gia": None if bot else u["tao_luc"], "quan_he": _quan_he(db, uid, khac),
                "so_bao_cao": 0 if bot else _so_bao_cao(db, khac)}


class Chan(BaseModel):
    chan: bool
    bao_cao: bool = False


@app.post("/api/nguoi/{khac}/chan")
def chan(khac: int, yc: Chan, uid: int = Depends(nguoi_dung_hien_tai)):
    """Chặn: người kia không nhắn, không mời kết bạn, không tìm thấy mình được nữa. Báo cáo = chặn + ghi nhận lừa đảo."""
    with phien() as db:
        u = db.mot("SELECT id, loai FROM nguoi_dung WHERE id = ?", khac)
        if not u or khac == uid or not _co_lien_he(db, uid, khac):
            raise HTTPException(404, "Không tìm thấy người này.")
        bot_ht = ("UPDATE phong_tap SET {} WHERE bot_id = ? AND hoi_thoai_id IN "
                  "(SELECT hoi_thoai_id FROM thanh_vien WHERE nguoi_dung_id = ?)")
        if yc.chan:
            if db.mot("SELECT 1 AS c FROM chan WHERE nguoi_chan = ? AND bi_chan = ?", uid, khac):
                if yc.bao_cao:
                    db.chay("UPDATE chan SET bao_cao = 1 WHERE nguoi_chan = ? AND bi_chan = ?", uid, khac)
            else:
                db.chay("INSERT INTO chan (nguoi_chan, bi_chan, bao_cao, tao_luc) VALUES (?, ?, ?, ?)",
                        uid, khac, int(yc.bao_cao), bay_gio())
            db.chay("DELETE FROM ket_ban WHERE (tu_id = ? AND den_id = ?) OR (tu_id = ? AND den_id = ?)", uid, khac, khac, uid)
            if u["loai"] == "bot":  # chặn bot: bot im luôn
                db.chay(bot_ht.format("hang_doi = '[]', gui_luc = 0, ket = 'chan', cho_ai = 0"), khac, uid)
        else:
            db.chay("DELETE FROM chan WHERE nguoi_chan = ? AND bi_chan = ?", uid, khac)
            if u["loai"] == "bot":
                db.chay(bot_ht.format("ket = NULL") + " AND ket = 'chan'", khac, uid)
        return {"quan_he": _quan_he(db, uid, khac)}


# ───────────────────────── Bot cho tài khoản dùng thử ─────────────────────────
def _trang_thai_tap(p: dict) -> dict:
    con = json.loads(p["hang_doi"])
    soan = bool(p.get("dang_soan")) and bay_gio() - p["dang_soan"] < 40_000
    return {"kich_ban": p["kich_ban"], "dang_go": bool(con) or soan, "ket": p["ket"],
            "can_tra_loi": bool(p.get("cho_ai")) and not p["ket"]}


def _bot_chay(db, p: dict) -> dict:
    """Gửi tin bot đã tới hạn. Cập nhật có điều kiện (hang_doi cũ) để hai tab cùng hỏi không gửi trùng."""
    hid = p["hoi_thoai_id"]
    con, goc, han = json.loads(p["hang_doi"]), p["hang_doi"], p["gui_luc"]
    bay = bay_gio()
    while con and han <= bay:
        tin = con.pop(0)
        han_moi = bay + PT.thoi_gian_go(con[0]) if con else 0
        moi = json.dumps(con, ensure_ascii=False)
        if not db.chay("UPDATE phong_tap SET hang_doi = ?, gui_luc = ? WHERE hoi_thoai_id = ? AND hang_doi = ?", moi, han_moi, hid, goc):
            return db.mot("SELECT * FROM phong_tap WHERE hoi_thoai_id = ?", hid)
        t = db.mot("INSERT INTO tin_nhan (hoi_thoai_id, nguoi_gui_id, noi_dung, tao_luc) VALUES (?, ?, ?, ?) RETURNING id",
                   hid, p["bot_id"], tin, bay)
        db.chay("UPDATE thanh_vien SET da_doc_den = ? WHERE hoi_thoai_id = ? AND nguoi_dung_id = ?", t["id"], hid, p["bot_id"])
        goc, han = moi, han_moi
    return {**p, "hang_doi": goc, "gui_luc": han}


def _bot_nhan(db, hid: int, noi_dung: str, tin_id: int):
    """Người dùng vừa nhắn cho bot: bot "đã xem" và đánh dấu cần trả lời. Trình duyệt sẽ gọi /bot (sau khi
    người dùng ngừng gõ một chút) để AI đọc đoạn chat và soạn câu trả lời."""
    p = db.mot("SELECT * FROM phong_tap WHERE hoi_thoai_id = ?", hid)
    if not p:
        return
    db.chay("UPDATE thanh_vien SET da_doc_den = ? WHERE hoi_thoai_id = ? AND nguoi_dung_id = ?", tin_id, hid, p["bot_id"])
    if not p["ket"]:
        db.chay("UPDATE phong_tap SET cho_ai = ? WHERE hoi_thoai_id = ?", bay_gio(), hid)


def _luot_du_phong(p: dict, noi_dung: str) -> tuple[list, int, int, str | None] | None:
    """Câu viết sẵn khi AI lỗi: trả (tin, luot, nghi, ket) hoặc None nếu hết kịch bản."""
    kb = PT.KICH_BAN[p["kich_ban"]]
    luot, nghi, ket = p["luot"], p["nghi"], None
    if PT.nghi_ngo(noi_dung):
        if nghi < len(kb["bi_nghi"]):
            tin, nghi = [kb["bi_nghi"][nghi]], nghi + 1
        else:
            tin, ket = [kb["bo_di"]], "bo_di"
    elif luot < len(kb["luot"]):
        tin, luot = kb["luot"][luot], luot + 1
    else:
        return None
    return tin, luot, nghi, ket


@app.post("/api/hoi-thoai/{hid}/bot")
def bot_tra_loi(hid: int, uid: int = Depends(nguoi_dung_hien_tai)):
    """Bot đọc đoạn chat và trả lời (AI). Nhận việc bằng cập nhật có điều kiện để hai tab không gọi AI hai lần."""
    with phien() as db:
        _thanh_vien(db, hid, uid)
        p = db.mot("SELECT * FROM phong_tap WHERE hoi_thoai_id = ?", hid)
        if not p or p["ket"] or not p["cho_ai"]:
            return {"bo_qua": True}
        if not db.chay("UPDATE phong_tap SET cho_ai = 0, dang_soan = ? WHERE hoi_thoai_id = ? AND cho_ai = ?",
                       bay_gio(), hid, p["cho_ai"]):
            return {"bo_qua": True}
        tin = list(reversed(db.nhieu(
            "SELECT nguoi_gui_id, noi_dung FROM tin_nhan WHERE hoi_thoai_id = ? ORDER BY id DESC LIMIT 30", hid)))
    # Gọi AI ngoài kết nối CSDL. Tin của người dùng được che số/CCCD/email trước khi gửi đi, như Lá chắn.
    hoi_thoai = [["bot", t["noi_dung"]] if t["nguoi_gui_id"] == p["bot_id"] else ["nguoi_dung", che(t["noi_dung"])] for t in tin]
    kq = PT.tra_loi_ai(p["kich_ban"], hoi_thoai, p["luot"])
    with phien() as db:
        p = db.mot("SELECT * FROM phong_tap WHERE hoi_thoai_id = ?", hid)
        if not p or p["ket"]:  # bị chặn / bắt đầu lại trong lúc AI đang soạn
            if p:
                db.chay("UPDATE phong_tap SET dang_soan = 0 WHERE hoi_thoai_id = ?", hid)
            return {"bo_qua": True}
        if kq:
            moi, luot, nghi, ket = kq["tin"], kq["buoc"], p["nghi"], "bo_di" if kq["bo_di"] else None
        else:
            cuoi = next((nd for ai, nd in reversed(hoi_thoai) if ai == "nguoi_dung"), "")
            du_phong = _luot_du_phong(p, cuoi)
            if not du_phong:
                db.chay("UPDATE phong_tap SET dang_soan = 0 WHERE hoi_thoai_id = ?", hid)
                return {"ai": False}
            moi, luot, nghi, ket = du_phong
        con = json.loads(p["hang_doi"])
        han = p["gui_luc"] if con else bay_gio() + 500
        db.chay("UPDATE phong_tap SET hang_doi = ?, gui_luc = ?, luot = ?, nghi = ?, ket = ?, dang_soan = 0 WHERE hoi_thoai_id = ?",
                json.dumps(con + list(moi), ensure_ascii=False), han, luot, nghi, ket, hid)
    return {"ai": bool(kq)}


def _bat_dau_lai(db, hid: int, ma: str, tre: int = 1500):
    kb = PT.KICH_BAN[ma]
    db.chay("DELETE FROM tin_nhan WHERE hoi_thoai_id = ?", hid)
    db.chay("DELETE FROM phan_tich WHERE hoi_thoai_id = ?", hid)
    db.chay("UPDATE thanh_vien SET da_doc_den = 0, bo_qua = NULL, xoa_den = 0 WHERE hoi_thoai_id = ?", hid)
    db.chay("UPDATE phong_tap SET luot = 1, nghi = 0, ket = NULL, cho_ai = 0, dang_soan = 0, hang_doi = ?, gui_luc = ? "
            "WHERE hoi_thoai_id = ?",
            json.dumps(kb["luot"][0], ensure_ascii=False), bay_gio() + tre, hid)


def _mo_chat_bot(db, uid: int, ma: str, tre: int) -> int:
    """Tạo (nếu chưa có) tài khoản bot của kịch bản `ma` và cuộc trò chuyện bot nhắn tới uid."""
    kb = PT.KICH_BAN[ma]
    db.chay("INSERT INTO nguoi_dung (so_dien_thoai, ten_hien_thi, mat_khau, tao_luc, loai) VALUES (?, ?, '!', ?, 'bot') "
            "ON CONFLICT (so_dien_thoai) DO NOTHING", kb["sdt"], kb["ten"], bay_gio())
    bot = db.mot("SELECT id, ten_hien_thi FROM nguoi_dung WHERE so_dien_thoai = ?", kb["sdt"])
    if bot["ten_hien_thi"] != kb["ten"]:
        db.chay("UPDATE nguoi_dung SET ten_hien_thi = ? WHERE id = ?", kb["ten"], bot["id"])
    cap = f"{min(uid, bot['id'])}-{max(uid, bot['id'])}"
    db.chay("INSERT INTO hoi_thoai (cap, tao_luc) VALUES (?, ?) ON CONFLICT (cap) DO NOTHING", cap, bay_gio())
    h = db.mot("SELECT id FROM hoi_thoai WHERE cap = ?", cap)
    for ai in (uid, bot["id"]):
        db.chay("INSERT INTO thanh_vien (hoi_thoai_id, nguoi_dung_id) VALUES (?, ?) ON CONFLICT DO NOTHING", h["id"], ai)
    if db.chay("INSERT INTO phong_tap (hoi_thoai_id, kich_ban, bot_id) VALUES (?, ?, ?) ON CONFLICT (hoi_thoai_id) DO NOTHING",
               h["id"], ma, bot["id"]):
        _bat_dau_lai(db, h["id"], ma, tre)
    return h["id"]


@app.post("/api/hoi-thoai/{hid}/lam-lai")
def lam_lai(hid: int, uid: int = Depends(nguoi_dung_hien_tai)):
    """Chỉ cho đoạn chat với bot: xoá sạch rồi bot nhắn lại từ đầu (để test lại)."""
    with phien() as db:
        _thanh_vien(db, hid, uid)
        p = db.mot("SELECT * FROM phong_tap WHERE hoi_thoai_id = ?", hid)
        if not p:
            raise HTTPException(404, "Chỉ bắt đầu lại được đoạn chat với tài khoản mẫu.")
        db.chay("DELETE FROM chan WHERE nguoi_chan = ? AND bi_chan = ?", uid, p["bot_id"])
        _bat_dau_lai(db, hid, p["kich_ban"])
    return {"ok": True}


# ───────────────────────── Lá chắn: phân tích ─────────────────────────
_KENH_LA = ("zalo", "messenger", "telegram", "facebook")


def _bo_kenh_doan(van_ban: str, hoi_thoai: list) -> str:
    """AI hay tự đoán kênh là Zalo. Đoạn chat diễn ra trên Chạm, nên nếu nó không hề nhắc
    tới Zalo/Messenger… thì bỏ tên kênh khỏi tin gửi người thân ("nhắn tin Zalo dụ" → "nhắn tin dụ")."""
    toan_bo = " ".join(nd for _, nd in hoi_thoai).lower()
    for k in _KENH_LA:
        if k not in toan_bo:
            van_ban = re.sub(rf"\s*\b(?:qua |trên |bằng )?{k}\b", "", van_ban, flags=re.IGNORECASE)
    return re.sub(r"\s{2,}", " ", van_ban).strip()
@app.post("/api/hoi-thoai/{hid}/phan-tich")
def phan_tich(hid: int, uid: int = Depends(nguoi_dung_hien_tai)):
    """Máy của người được bảo vệ gọi sau khi có tin mới. Máy chủ tự đọc đoạn chat, không tin dữ liệu từ trình duyệt."""
    with phien() as db:
        tv = _thanh_vien(db, hid, uid)
        u = db.mot("SELECT la_chan_bat, dong_y_luc FROM nguoi_dung WHERE id = ?", uid)
        if not (u["la_chan_bat"] and u["dong_y_luc"] and tv["la_chan"]):
            return {"bo_qua": "tat"}
        tin = list(reversed(db.nhieu(
            "SELECT id, nguoi_gui_id, noi_dung FROM tin_nhan WHERE hoi_thoai_id = ? AND id > ? ORDER BY id DESC LIMIT ?",
            hid, tv["xoa_den"], SO_TIN_PHAN_TICH)))
        if not tin or not any(t["nguoi_gui_id"] != uid for t in tin):
            return {"bo_qua": "chua_co_tin"}
        cu = db.mot("SELECT * FROM phan_tich WHERE hoi_thoai_id = ? AND nguoi_dung_id = ? ORDER BY id DESC LIMIT 1", hid, uid)
        if cu and cu["den_tin_id"] >= tin[-1]["id"]:
            return {"canh_bao": _dinh_dang_canh_bao(db, cu, tv["bo_qua"])}
        gan_day = db.mot("SELECT COUNT(*) AS n FROM phan_tich WHERE nguoi_dung_id = ? AND tao_luc > ?", uid, bay_gio() - 60_000)
        if gan_day["n"] >= 8:
            return {"bo_qua": "nhanh"}

    # Gọi AI ngoài kết nối CSDL (mất vài giây).
    hoi_thoai = [["nguoi_dung" if t["nguoi_gui_id"] == uid else "doi_phuong", t["noi_dung"]] for t in tin]
    if not _dong_thoi.acquire(timeout=60):
        raise HTTPException(503, "Lá chắn đang bận, sẽ thử lại sau.")
    try:
        kq = soi(hoi_thoai, KENH)
    except Exception as e:  # LoiSoi, lỗi mạng, JSON lệch schema…
        print(f"phan_tich loi: {type(e).__name__}: {str(e)[:200]}", file=sys.stderr)
        raise HTTPException(503, "Lá chắn tạm thời chưa kiểm tra được.")
    finally:
        _dong_thoi.release()
    kq = {k: v for k, v in kq.items() if not k.startswith("_")}
    kq["tom_tat_cho_nguoi_than"] = _bo_kenh_doan(kq.get("tom_tat_cho_nguoi_than", ""), hoi_thoai)
    # Đổi số thứ tự tin (trong cửa sổ gửi AI) sang id tin thật để giao diện tô đúng bong bóng.
    for bc in kq["bang_chung"]:
        i = bc.get("tin", -1)
        bc["tin_id"] = tin[i]["id"] if 0 <= i < len(tin) else None
    with phien() as db:
        pt = db.mot(
            "INSERT INTO phan_tich (hoi_thoai_id, nguoi_dung_id, den_tin_id, muc_do, buoc, ket_qua, tao_luc) "
            "VALUES (?, ?, ?, ?, ?, ?, ?) RETURNING *",
            hid, uid, tin[-1]["id"], kq["muc_do"], int(kq["buoc"]), json.dumps(kq, ensure_ascii=False), bay_gio())
        tv = _thanh_vien(db, hid, uid)
        return {"canh_bao": _dinh_dang_canh_bao(db, pt, tv["bo_qua"])}


# ───────────────────────── Trang ─────────────────────────
@app.get("/")
def trang_chu(req: Request):
    """Chưa đăng nhập: mở phần demo trước, nút trong demo dẫn vào /app. Đã đăng nhập: vào thẳng app."""
    if _doc_phien(req.cookies.get(TEN_COOKIE)) is None:
        return trang_demo()
    return trang_app()


@app.get("/app")
def trang_app():
    return FileResponse(THU_MUC / "static" / "index.html", headers={"Cache-Control": "no-cache"})


@app.get("/demo", include_in_schema=False)
def trang_demo():
    return FileResponse(
        THU_MUC / "static" / "demo.html",
        headers={
            "Cache-Control": "no-cache",
            "Content-Security-Policy": (
                "default-src 'none'; script-src 'self'; style-src 'self' https://fonts.googleapis.com; "
                "font-src https://fonts.gstatic.com; img-src 'self'; "
                "base-uri 'none'; form-action 'none'; frame-ancestors 'none'"
            ),
        },
    )


@app.get("/healthz")
def healthz():
    return {"ok": True}


app.mount("/static", StaticFiles(directory=THU_MUC / "static"), name="static")
