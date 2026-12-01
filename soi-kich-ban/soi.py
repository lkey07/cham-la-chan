"""Soi kịch bản: phân tích một đoạn chat, trả về kết quả có cấu trúc.

Nhà cung cấp chọn bằng biến NHA_CUNG_CAP trong soi-kich-ban/.env: "gemini" (mặc định) hoặc "claude".
Thông tin cá nhân (số điện thoại, số tài khoản, CCCD, email) được che trên máy TRƯỚC khi gửi.

Dùng như thư viện:
    from soi import soi
    kq = soi([["doi_phuong", "..."], ["nguoi_dung", "..."]], kenh="zalo")

Dùng từ dòng lệnh:
    python soi-kich-ban/soi.py --ca dev-005          # chạy một ca trong du-lieu/dev.yaml
    python soi-kich-ban/soi.py chat.txt              # file chat: dòng "Họ: ..." / "Tôi: ..."
"""
import argparse
import html
import json
import os
import random
import sys
import time
import unicodedata
from pathlib import Path

import yaml
from dotenv import load_dotenv

THU_MUC = Path(__file__).resolve().parent
sys.path.insert(0, str(THU_MUC))
load_dotenv(THU_MUC / ".env")
from che_thong_tin import che_hoi_thoai  # noqa: E402
from prompt import GOC, SCHEMA, system_prompt, system_text, tin_nhan_user  # noqa: E402

NHA_CUNG_CAP = os.getenv("NHA_CUNG_CAP", "gemini").lower()
MODEL = {
    "gemini": os.getenv("GEMINI_MODEL", "gemini-3.8-flash"),
    "claude": os.getenv("CLAUDE_MODEL", "claude-opus-5-5"),
}[NHA_CUNG_CAP]
EFFORT = "medium"  # chỉ dùng cho Claude
# Gemini miễn phí hay quá tải: model chính trước, các bản lite làm dự phòng.
CHUOI_GEMINI = [MODEL] + [m for m in os.getenv("GEMINI_DU_PHONG", "gemini-3.5-flash-lite,gemini-3.1-flash-lite").split(",") if m and m != MODEL]
GIAY_TOI_DA = int(os.getenv("GEMINI_GIAY_TOI_DA", "90"))  # serverless (Vercel) nên đặt thấp hơn, vd. 25
GIAY_BO_QUA = 120  # model vừa quá tải thì bỏ qua trong khoảng này
_bo_qua_den: dict[str, float] = {}


class LoiSoi(Exception):
    pass


# ───────────────────────── Gemini ─────────────────────────
_gemini = None


def _goi_gemini(contents, system: str | None = None, schema: dict | None = None) -> tuple[str, dict, str]:
    """Thử lần lượt các model trong CHUOI_GEMINI. contents: chuỗi, hoặc danh sách (ảnh + chữ).

    503/504/hết giờ (model quá tải) → chuyển ngay model kế. 429 (vượt hạn mức) → chờ rồi thử lại.
    """
    global _gemini
    from google import genai
    from google.genai import errors, types

    if _gemini is None:
        _gemini = genai.Client(
            api_key=os.environ["GEMINI_API_KEY"],
            http_options=types.HttpOptions(timeout=GIAY_TOI_DA * 1000),
        )
    cau_hinh = types.GenerateContentConfig(
        system_instruction=system or system_text(),
        response_mime_type="application/json",
        response_json_schema=schema or SCHEMA,
    )
    user = contents
    r, model, loi_cuoi = None, None, None
    for vong in range(3):
        for model in CHUOI_GEMINI:
            # Model vừa quá tải thì tạm bỏ qua, trừ khi là lựa chọn cuối cùng.
            if _bo_qua_den.get(model, 0) > time.time() and model != CHUOI_GEMINI[-1]:
                continue
            try:
                r = _gemini.models.generate_content(model=model, contents=user, config=cau_hinh)
                break
            except errors.APIError as e:
                loi_cuoi = f"{model} {e.code}"
                print(f"    ↻ {loi_cuoi}", file=sys.stderr)
                if e.code == 429 and model == CHUOI_GEMINI[-1]:
                    # Hết hạn mức ở cả model cuối cùng: buộc phải chờ.
                    time.sleep(20 * (vong + 1) + random.uniform(0, 5))
                elif e.code in (429, 500, 503, 504):
                    # Quá tải hoặc hết hạn mức: chuyển ngay model kế, tạm bỏ qua model này.
                    _bo_qua_den[model] = time.time() + (GIAY_BO_QUA * 5 if e.code == 429 else GIAY_BO_QUA)
                else:
                    raise LoiSoi(f"Gemini lỗi {e.code}: {str(e)[:200]}") from e
            except Exception as e:  # hết giờ, lỗi mạng
                loi_cuoi = f"{model} {type(e).__name__}"
                print(f"    ↻ {loi_cuoi}", file=sys.stderr)
                _bo_qua_den[model] = time.time() + GIAY_BO_QUA
        if r is not None:
            break
        time.sleep(10)
    if r is None:
        raise LoiSoi(f"mọi model Gemini đều không trả lời (lần cuối: {loi_cuoi})")
    if not r.text:
        ly_do = r.candidates[0].finish_reason if r.candidates else r.prompt_feedback
        raise LoiSoi(f"Gemini không trả nội dung ({ly_do})")
    u = r.usage_metadata
    cache = u.cached_content_token_count or 0
    usage = {
        "input": (u.prompt_token_count or 0) - cache,
        "cache_read": cache,
        "cache_write": 0,
        "output": (u.candidates_token_count or 0) + (u.thoughts_token_count or 0),
    }
    return r.text, usage, model


# ───────────────────────── Claude ─────────────────────────
_claude = None


def _goi_claude(user: str, effort: str) -> tuple[str, dict, str]:
    global _claude
    import anthropic

    if _claude is None:
        _claude = anthropic.Anthropic(max_retries=4)
    resp = _claude.beta.messages.create(
        model=MODEL,
        max_tokens=16000,
        betas=["server-side-fallback-2026-07-01"],
        fallbacks="default",  # bị từ chối thì tự chạy lại trên model dự phòng
        system=system_prompt(),
        messages=[{"role": "user", "content": user}],
        output_config={"effort": effort, "format": {"type": "json_schema", "schema": SCHEMA}},
    )
    if resp.stop_reason == "refusal":
        loai = resp.stop_details.category if resp.stop_details else None
        raise LoiSoi(f"model từ chối (loại: {loai})")
    if resp.stop_reason == "max_tokens":
        raise LoiSoi("hết max_tokens trước khi trả lời xong")
    van_ban = next((b.text for b in resp.content if b.type == "text"), None)
    if van_ban is None:
        raise LoiSoi("không có khối text trong phản hồi")
    usage = {
        "input": resp.usage.input_tokens,
        "cache_read": resp.usage.cache_read_input_tokens or 0,
        "cache_write": resp.usage.cache_creation_input_tokens or 0,
        "output": resp.usage.output_tokens,
    }
    return van_ban, usage, resp.model


# ───────────────────────── Chung ─────────────────────────
def _chuan(s: str) -> str:
    # Không phân biệt hoa/thường: model hay viết hoa chữ đầu câu trích.
    return " ".join(unicodedata.normalize("NFC", s).lower().split())


def soi(hoi_thoai: list, kenh: str | None = None, effort: str = EFFORT) -> dict:
    """Trả về dict theo SCHEMA, kèm '_usage', '_model', '_nha_cung_cap'."""
    da_che = che_hoi_thoai(hoi_thoai)
    user = tin_nhan_user(da_che, kenh)
    if NHA_CUNG_CAP == "gemini":
        van_ban, usage, model = _goi_gemini(user)
    else:
        van_ban, usage, model = _goi_claude(user, effort)
    try:
        kq = json.loads(van_ban)
    except json.JSONDecodeError as e:
        raise LoiSoi(f"JSON không hợp lệ: {van_ban[:120]}") from e

    # Lưới an toàn: chèn lệnh nhắm vào AI luôn là lừa đảo, bất kể model kết luận gì.
    if kq["chen_lenh_ai"]:
        kq["lua_dao"] = True
        kq["muc_do"] = "nguy_hiem"

    # Lưới an toàn cho Vòng tròn tin cậy: model đôi khi quên viết tóm tắt dù đã thấy cô lập.
    # Không có tóm tắt thì thẻ không hiện, nên soạn một bản dự phòng theo kênh.
    if kq["co_lap"] and not kq["tom_tat_cho_nguoi_than"].strip():
        cach = {"cuoc_goi": "gọi điện cho", None: "liên lạc với"}.get(kenh, "nhắn tin cho")
        kq["tom_tat_cho_nguoi_than"] = (
            f"Có người đang {cach} mình, có dấu hiệu lừa đảo và dặn mình không được kể với ai. "
            "Gọi lại cho mình ngay nhé."
        )
        kq["_tom_tat_du_phong"] = True

    # Đánh dấu trích dẫn có đúng nguyên văn không (so với bản ĐÃ CHE mà model nhìn thấy).
    for bc in kq["bang_chung"]:
        bc["trich"] = html.unescape(bc["trich"])
        i = bc["tin"]
        bc["khop_nguyen_van"] = 0 <= i < len(da_che) and _chuan(bc["trich"]) in _chuan(da_che[i][1])

    kq["_nha_cung_cap"] = NHA_CUNG_CAP
    kq["_model"] = model
    kq["_usage"] = usage
    return kq


def _doc_file_chat(p: Path) -> list:
    """Mỗi dòng 'Họ: ...' hoặc 'Tôi: ...'; dòng không có tiền tố nối vào tin trước."""
    ht = []
    for dong in p.read_text(encoding="utf-8").splitlines():
        if not dong.strip():
            continue
        dau, _, sau = dong.partition(":")
        ai = {"họ": "doi_phuong", "ho": "doi_phuong", "tôi": "nguoi_dung", "toi": "nguoi_dung"}.get(dau.strip().lower())
        if ai:
            ht.append([ai, sau.strip()])
        elif ht:
            ht[-1][1] += "\n" + dong.strip()
        else:
            ht.append(["doi_phuong", dong.strip()])
    return ht


def main():
    ap = argparse.ArgumentParser(description="Soi một đoạn chat")
    ap.add_argument("file", nargs="?", help="file chat (dòng 'Họ: ...' / 'Tôi: ...')")
    ap.add_argument("--ca", help="id một ca trong du-lieu/dev.yaml")
    ap.add_argument("--kenh", help="zalo, messenger, sms, cuoc_goi…")
    ap.add_argument("--effort", default=EFFORT)
    a = ap.parse_args()

    if a.ca:
        ds = yaml.safe_load((GOC / "du-lieu" / "dev.yaml").read_text(encoding="utf-8"))
        ca = next((c for c in ds if c["id"] == a.ca), None)
        if ca is None:
            sys.exit(f"Không có ca {a.ca} trong dev.yaml (ca test không được chạy lẻ ở đây).")
        hoi_thoai, kenh = ca["hoi_thoai"], ca.get("kenh")
    elif a.file:
        hoi_thoai, kenh = _doc_file_chat(Path(a.file)), a.kenh
    else:
        ap.error("cần file chat hoặc --ca")

    kq = soi(hoi_thoai, kenh, a.effort)
    print(json.dumps(kq, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
