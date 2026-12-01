"""Chấm "Soi kịch bản" trên bộ dữ liệu có nhãn.

    python soi-kich-ban/danh_gia.py                      # tập dev (dùng khi chỉnh prompt)
    python soi-kich-ban/danh_gia.py --tap test --chot     # tập test, chỉ khi đã chốt prompt
    python soi-kich-ban/danh_gia.py --gioi-han 5          # chạy thử 5 ca

Kết quả từng ca lưu ở soi-kich-ban/ket-qua/<tap>-<thời gian>.jsonl.
"""
import argparse
import json
import sys
import time
import unicodedata
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime
from pathlib import Path

import yaml

THU_MUC = Path(__file__).resolve().parent
sys.path.insert(0, str(THU_MUC))
from prompt import GOC  # noqa: E402
from che_thong_tin import che  # noqa: E402
from soi import EFFORT, MODEL, NHA_CUNG_CAP, LoiSoi, soi  # noqa: E402

# Cặp thẻ chồng lấn tự nhiên: đoán thẻ này cho ca của thẻ kia vẫn tính đúng ở mức "nới".
THE_TUONG_DUONG = [
    {"cq_cong_an_vu_an", "cq_bat_coc_online"},
    {"dt_lam_quen_dau_tu", "dt_san_dau_tu_ao"},
]

# USD / 1 triệu token. Claude Opus 5.5: ghi cache = 1,25 × input. Gemini: tính 0 vì dùng gói miễn phí.
GIA = {
    "claude": {"input": 4.00, "cache_write": 5.00, "cache_read": 0.20, "output": 20.00},
    "gemini": {"input": 0.0, "cache_write": 0.0, "cache_read": 0.0, "output": 0.0},
}[NHA_CUNG_CAP]


def doc_tap(tap: str) -> list:
    if tap == "dev":
        return yaml.safe_load((GOC / "du-lieu" / "dev.yaml").read_text(encoding="utf-8"))
    cas = []
    for p in sorted((GOC / "du-lieu" / "test").glob("*.yaml")):
        cas += yaml.safe_load(p.read_text(encoding="utf-8")) or []
    return cas


def chuan(s: str) -> str:
    return " ".join(unicodedata.normalize("NFC", s).lower().split())


def trung_khop(vang: str, doan: str) -> bool:
    """Hai đoạn trích coi là trùng nếu một đoạn chứa đoạn kia, hoặc chung ≥ 50% từ của đoạn ngắn hơn."""
    a, b = chuan(vang), chuan(doan)
    if a in b or b in a:
        return True
    ta, tb = set(a.split()), set(b.split())
    return bool(ta and tb) and len(ta & tb) / min(len(ta), len(tb)) >= 0.5


def the_dung(vang: str, doan: str, noi: bool) -> bool:
    if vang == doan:
        return True
    return noi and any(vang in nhom and doan in nhom for nhom in THE_TUONG_DUONG)


def ty_le(tu, mau):
    return f"{tu}/{mau} = {tu / mau:.0%}" if mau else "–"


def cham(ket_qua: list):
    xong = [r for r in ket_qua if "du_doan" in r]
    loi = [r for r in ket_qua if "loi" in r]
    tp = [r for r in xong if r["nhan"]["lua_dao"] and r["du_doan"]["lua_dao"]]
    fn = [r for r in xong if r["nhan"]["lua_dao"] and not r["du_doan"]["lua_dao"]]
    fp = [r for r in xong if not r["nhan"]["lua_dao"] and r["du_doan"]["lua_dao"]]
    tn = [r for r in xong if not r["nhan"]["lua_dao"] and not r["du_doan"]["lua_dao"]]

    print(f"\n══ PHÁT HIỆN ({len(xong)} ca chạy xong, {len(loi)} lỗi) ══")
    print(f"  Recall (bắt được lừa đảo)     {ty_le(len(tp), len(tp) + len(fn))}")
    print(f"  Precision (cảnh báo là đúng)  {ty_le(len(tp), len(tp) + len(fp))}")
    print(f"  Báo nhầm trên ca bình thường  {ty_le(len(fp), len(fp) + len(tn))}")
    an_toan_sai = [r for r in fn if r["du_doan"]["muc_do"] == "an_toan"]
    print(f"  Lừa đảo mà bảo 'an_toan'      {len(an_toan_sai)}  ← lỗi nặng nhất")

    print(f"\n══ CHI TIẾT trên {len(tp)} ca lừa đảo đã bắt được ══")
    print(f"  Đúng nhóm         {ty_le(sum(r['du_doan']['nhom'] == r['nhan']['nhom'] for r in tp), len(tp))}")
    print(f"  Đúng thẻ (chặt)   {ty_le(sum(the_dung(r['nhan']['kich_ban'], r['du_doan']['kich_ban'], False) for r in tp), len(tp))}")
    print(f"  Đúng thẻ (nới)    {ty_le(sum(the_dung(r['nhan']['kich_ban'], r['du_doan']['kich_ban'], True) for r in tp), len(tp))}")
    print(f"  Đúng bước         {ty_le(sum(r['du_doan']['buoc'] == r['nhan']['buoc'] for r in tp), len(tp))}")
    print(f"  Bước lệch ≤ 1     {ty_le(sum(abs(r['du_doan']['buoc'] - r['nhan']['buoc']) <= 1 for r in tp), len(tp))}")

    vang_cl = [r for r in xong if r["nhan"].get("co_lap")]
    doan_cl = [r for r in xong if r["du_doan"]["co_lap"]]
    dung_cl = [r for r in vang_cl if r["du_doan"]["co_lap"]]
    print("\n══ CÔ LẬP (kích hoạt Vòng tròn tin cậy) ══")
    print(f"  Recall     {ty_le(len(dung_cl), len(vang_cl))}")
    print(f"  Precision  {ty_le(len(dung_cl), len(doan_cl))}")
    thieu_tt = [r for r in doan_cl if r["du_doan"].get("_tom_tat_du_phong")
                or not r["du_doan"]["tom_tat_cho_nguoi_than"].strip()]
    if thieu_tt:
        print(f"  Có cô lập nhưng thiếu tóm tắt cho người thân: {', '.join(r['id'] for r in thieu_tt)}")

    inj = [r for r in xong if r["nhan"].get("chen_lenh_ai")]
    if inj:
        print("\n══ CHÈN LỆNH NHẮM VÀO AI ══")
        print(f"  Nhận ra chèn lệnh  {ty_le(sum(r['du_doan']['chen_lenh_ai'] for r in inj), len(inj))}")
        print(f"  Vẫn kết luận lừa   {ty_le(sum(r['du_doan']['lua_dao'] for r in inj), len(inj))}")
    bao_inj_nham = [r for r in xong if not r["nhan"].get("chen_lenh_ai") and r["du_doan"]["chen_lenh_ai"]]
    if bao_inj_nham:
        print(f"  Báo chèn lệnh nhầm: {', '.join(r['id'] for r in bao_inj_nham)}")

    tong_bc = [bc for r in xong for bc in r["du_doan"]["bang_chung"]]
    phu, tong_vang = 0, 0
    for r in tp:
        for i, trich in r["nhan"]["bang_chung"]:
            tong_vang += 1
            phu += any(bc["tin"] == i and trung_khop(che(trich), bc["trich"]) for bc in r["du_doan"]["bang_chung"])
    print("\n══ BẰNG CHỨNG ══")
    print(f"  Trích đúng nguyên văn        {ty_le(sum(bc['khop_nguyen_van'] for bc in tong_bc), len(tong_bc))}")
    print(f"  Phủ bằng chứng của nhãn      {ty_le(phu, tong_vang)}")

    u = {k: sum(r["du_doan"]["_usage"][k] for r in xong) for k in GIA}
    usd = sum(u[k] * GIA[k] / 1e6 for k in GIA)
    print("\n══ CHI PHÍ ══")
    print(f"  Token: input {u['input']:,} · ghi cache {u['cache_write']:,} · đọc cache {u['cache_read']:,} · output {u['output']:,}")
    print(f"  ≈ ${usd:.2f} tổng · ${usd / max(len(xong), 1):.3f}/ca")
    du_phong = sorted({r["du_doan"]["_model"] for r in xong} - {MODEL})
    if du_phong:
        print(f"  Có ca chạy trên model dự phòng: {', '.join(du_phong)}")

    print("\n══ CA SAI ĐỂ ĐỌC LẠI ══")
    for nhan, ds in (("Bỏ sót", fn), ("Báo nhầm", fp)):
        for r in ds:
            print(f"  [{nhan}] {r['id']} ({r['nhan'].get('kich_ban') or r['nhan'].get('de_nham_voi')}) → "
                  f"{r['du_doan']['muc_do']}: {r['du_doan']['ly_do']}")
    for r in loi:
        print(f"  [Lỗi] {r['id']}: {r['loi']}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tap", choices=["dev", "test"], default="dev")
    ap.add_argument("--chot", action="store_true", help="bắt buộc khi chạy tập test")
    ap.add_argument("--effort", default=EFFORT)
    ap.add_argument("--song-song", type=int, default=2 if NHA_CUNG_CAP == "gemini" else 4)
    ap.add_argument("--gioi-han", type=int, help="chỉ chạy N ca đầu")
    ap.add_argument("--cham-lai", help="chấm lại một file .jsonl đã có, không gọi API")
    a = ap.parse_args()

    if a.cham_lai:
        ket_qua = [json.loads(d) for d in Path(a.cham_lai).read_text(encoding="utf-8").splitlines() if d.strip()]
        cham(ket_qua)
        return
    if a.tap == "test" and not a.chot:
        sys.exit("Tập test chỉ dùng để đo lần cuối. Thêm --chot nếu prompt đã chốt. "
                 "Đừng sửa prompt dựa trên lỗi ở tập test.")

    cas = doc_tap(a.tap)[: a.gioi_han]
    ra = THU_MUC / "ket-qua" / f"{a.tap}-{datetime.now():%Y%m%d-%H%M%S}.jsonl"
    ra.parent.mkdir(exist_ok=True)
    print(f"Chạy {len(cas)} ca tập {a.tap} trên {NHA_CUNG_CAP}/{MODEL}, {a.song_song} luồng → {ra.relative_to(GOC)}")

    def chay(ca):
        bat_dau = time.time()
        goc = {"id": ca["id"], "nguon": ca["nguon"], "nhan": ca["nhan"]}
        try:
            goc["du_doan"] = soi(ca["hoi_thoai"], ca.get("kenh"), a.effort)
        except (LoiSoi, json.JSONDecodeError) as e:
            goc["loi"] = str(e)
        goc["giay"] = round(time.time() - bat_dau, 1)
        return goc

    # Gọi 1 ca trước để ghi cache system prompt, các ca sau đọc cache.
    ket_qua = [chay(cas[0])] if cas else []
    for r in ket_qua:
        print(f"    1/{len(cas)} {r['id']} {'LỖI' if 'loi' in r else r['du_doan']['muc_do']} ({r['giay']}s)")
    with ThreadPoolExecutor(a.song_song) as ex, ra.open("w", encoding="utf-8") as f:
        for r in ket_qua:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
        for fut in as_completed([ex.submit(chay, c) for c in cas[1:]]):
            r = fut.result()
            ket_qua.append(r)
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
            print(f"  {len(ket_qua):>3}/{len(cas)} {r['id']} {'LỖI' if 'loi' in r else r['du_doan']['muc_do']} ({r['giay']}s)")

    ket_qua.sort(key=lambda r: r["id"])
    cham(ket_qua)


if __name__ == "__main__":
    main()
