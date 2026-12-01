"""Web demo "Soi kịch bản".

Chạy thử trên máy:   uvicorn web.app:app --reload        (từ thư mục gốc dự án)
Biến môi trường:     GEMINI_API_KEY (hoặc đặt trong soi-kich-ban/.env), NHA_CUNG_CAP

Máy chủ KHÔNG lưu và KHÔNG ghi log nội dung đoạn chat. Thông tin cá nhân được che trước khi gửi AI.
"""
import base64
import binascii
import sys
import threading
import time
from collections import defaultdict, deque
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

GOC = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(GOC / "soi-kich-ban"))
from che_thong_tin import che_hoi_thoai  # noqa: E402
from doc_anh import doc_anh  # noqa: E402
from prompt import KHO  # noqa: E402
from soi import LoiSoi, soi  # noqa: E402

app = FastAPI(title="Soi kịch bản", docs_url=None, redoc_url=None)

# Giữ hạn mức miễn phí: mỗi IP tối đa 8 lượt/phút, toàn máy chủ tối đa 4 lượt chạy cùng lúc.
LUOT_MOI_PHUT = 8
_lich_su_ip: dict[str, deque] = defaultdict(deque)
_khoa_ip = threading.Lock()
_dong_thoi = threading.BoundedSemaphore(4)


class Tin(BaseModel):
    ai: Literal["doi_phuong", "nguoi_dung"]
    noi_dung: str = Field(min_length=1, max_length=4000)


class YeuCau(BaseModel):
    hoi_thoai: list[Tin] = Field(min_length=1, max_length=40)
    kenh: Literal["zalo", "messenger", "sms", "cuoc_goi", "telegram", "email", "facebook", "khac"] | None = None


def _ip(req: Request) -> str:
    # Sau proxy (Hugging Face, Render) IP thật nằm ở X-Forwarded-For.
    fwd = req.headers.get("x-forwarded-for")
    return fwd.split(",")[0].strip() if fwd else (req.client.host if req.client else "?")


def _kiem_tra_luot(ip: str):
    bay_gio = time.time()
    with _khoa_ip:
        q = _lich_su_ip[ip]
        while q and bay_gio - q[0] > 60:
            q.popleft()
        if len(q) >= LUOT_MOI_PHUT:
            raise HTTPException(429, "Bạn soi hơi nhanh, đợi khoảng một phút rồi thử lại nhé.")
        q.append(bay_gio)


@app.get("/")
def trang_chu():
    return FileResponse(Path(__file__).parent / "index.html", headers={"Cache-Control": "no-cache"})


@app.get("/api/meta")
def meta():
    return {
        "nhom": KHO["nhom"],
        "the": {k["id"]: {"ten": k["ten"], "nhom": k["nhom"]} for k in KHO["kich_ban"]},
    }


@app.post("/api/soi")
def api_soi(yc: YeuCau, req: Request):  # def thường: FastAPI chạy trong threadpool, không chặn server
    _kiem_tra_luot(_ip(req))
    hoi_thoai = [[t.ai, t.noi_dung] for t in yc.hoi_thoai]
    if not _dong_thoi.acquire(timeout=60):
        raise HTTPException(503, "Máy chủ đang bận, thử lại sau ít giây nhé.")
    try:
        kq = soi(hoi_thoai, yc.kenh)
    except LoiSoi:
        raise HTTPException(503, "AI đang quá tải, thử lại sau ít giây nhé.")
    finally:
        _dong_thoi.release()
    # Trả về đoạn chat ĐÃ CHE để giao diện hiển thị đúng thứ AI nhìn thấy.
    return {"ket_qua": {k: v for k, v in kq.items() if not k.startswith("_")},
            "hoi_thoai_da_che": che_hoi_thoai(hoi_thoai)}


class Anh(BaseModel):
    du_lieu: str = Field(max_length=8_000_000)  # data URL: "data:image/jpeg;base64,..."


class YeuCauAnh(BaseModel):
    anh: list[Anh] = Field(min_length=1, max_length=4)


MIME_ANH = {"image/png", "image/jpeg", "image/webp"}


@app.post("/api/doc-anh")
def api_doc_anh(yc: YeuCauAnh, req: Request):
    """Chép đoạn chat trong ảnh chụp màn hình thành từng tin. Ảnh không được lưu."""
    _kiem_tra_luot(_ip(req))
    ds = []
    for a in yc.anh:
        dau, _, b64 = a.du_lieu.partition(",")
        mime = dau.removeprefix("data:").split(";")[0]
        if mime not in MIME_ANH or not b64:
            raise HTTPException(400, "Chỉ nhận ảnh PNG, JPG hoặc WEBP.")
        try:
            du_lieu = base64.b64decode(b64, validate=True)
        except binascii.Error:
            raise HTTPException(400, "Ảnh bị lỗi, thử chọn lại nhé.")
        if len(du_lieu) > 5_000_000:
            raise HTTPException(413, "Ảnh quá lớn (tối đa 5 MB mỗi ảnh).")
        ds.append((du_lieu, mime))
    if not _dong_thoi.acquire(timeout=60):
        raise HTTPException(503, "Máy chủ đang bận, thử lại sau ít giây nhé.")
    try:
        kq = doc_anh(ds)
    except LoiSoi:
        raise HTTPException(503, "AI đang quá tải, thử lại sau ít giây nhé.")
    finally:
        _dong_thoi.release()
    if not kq["doc_duoc"] or not kq["hoi_thoai"]:
        raise HTTPException(422, "Không thấy đoạn chat trong ảnh. " + (kq.get("ly_do") or "Thử ảnh khác hoặc dán chữ vào ô nhé."))
    return {"kenh": kq["kenh"], "hoi_thoai": kq["hoi_thoai"][:40]}


@app.get("/vi-du-anh.jpg")
def vi_du_anh():
    return FileResponse(Path(__file__).parent / "vi-du-anh.jpg")


@app.get("/healthz")
def healthz():
    return {"ok": True}
