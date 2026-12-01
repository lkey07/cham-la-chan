"""Kiểm tra và thống kê bộ dữ liệu "Soi kịch bản".

Chạy:  python du-lieu/kiem-tra.py
Thoát với mã 1 nếu có LỖI (cảnh báo không làm fail).
"""
import re
import sys
import unicodedata
from collections import Counter
from pathlib import Path

import yaml

GOC = Path(__file__).resolve().parent
FILE_DEV = GOC / "dev.yaml"
THU_MUC_TEST = GOC / "test"

NGUON_HOP_LE = {"cong_khai", "hop_thu", "dong_vai"}
KENH_HOP_LE = {"zalo", "messenger", "sms", "cuoc_goi", "telegram", "email", "facebook", "khac"}
AI_HOP_LE = {"doi_phuong", "nguoi_dung"}

# Mục tiêu theo báo cáo (bao-cao-nghien-cuu.tex, mục Hướng dữ liệu)
MUC_TIEU_TEST = 150
TI_LE_NGUON = {"cong_khai": 0.40, "hop_thu": 0.10, "dong_vai": 0.50}
TI_LE_KHONG_LUA = 1 / 3

loi, canh_bao = [], []


def chuan_hoa(s: str) -> str:
    s = unicodedata.normalize("NFC", s).lower()
    return re.sub(r"\s+", " ", s).strip()


def doc_yaml(p: Path):
    with p.open(encoding="utf-8") as f:
        return yaml.safe_load(f) or []


# ── Thẻ kịch bản ──────────────────────────────────────────
kb = doc_yaml(GOC / "kich-ban.yaml")
the = {}
for k in kb["kich_ban"]:
    if k["id"] in the:
        loi.append(f"kich-ban: trùng id {k['id']}")
    the[k["id"]] = k
    if k["nhom"] not in kb["nhom"]:
        loi.append(f"kich-ban {k['id']}: nhóm {k['nhom']} không hợp lệ")
    if not k.get("nguon"):
        loi.append(f"kich-ban {k['id']}: thiếu nguồn")

# ── Ca kiểm thử ───────────────────────────────────────────
tap = {"dev": [], "test": []}
if FILE_DEV.exists():
    tap["dev"] = [(FILE_DEV.name, c) for c in doc_yaml(FILE_DEV)]
for p in sorted(THU_MUC_TEST.glob("*.yaml")):
    tap["test"] += [(f"test/{p.name}", c) for c in doc_yaml(p)]

da_thay_id = set()


def kiem_ca(ten_file, c):
    cid = c.get("id", "?")
    vt = f"{ten_file}:{cid}"
    if cid in da_thay_id:
        loi.append(f"{vt}: trùng id")
    da_thay_id.add(cid)

    if c.get("nguon") not in NGUON_HOP_LE:
        loi.append(f"{vt}: nguon phải là một trong {sorted(NGUON_HOP_LE)}")
    if c.get("nguon") == "cong_khai" and not c.get("nguon_url"):
        loi.append(f"{vt}: ca cong_khai phải có nguon_url")
    if c.get("kenh") not in KENH_HOP_LE:
        loi.append(f"{vt}: kenh '{c.get('kenh')}' không hợp lệ")
    if c.get("nguon") in {"dong_vai", "cong_khai"} and not c.get("nguoi_duyet"):
        canh_bao.append(f"{vt}: chưa có người duyệt")

    ht = c.get("hoi_thoai") or []
    if not ht:
        loi.append(f"{vt}: hoi_thoai rỗng")
    for i, tin in enumerate(ht):
        if not (isinstance(tin, list) and len(tin) == 2 and tin[0] in AI_HOP_LE and isinstance(tin[1], str)):
            loi.append(f"{vt}: tin {i} phải có dạng [doi_phuong|nguoi_dung, \"nội dung\"]")

    n = c.get("nhan") or {}
    lua = n.get("lua_dao")
    if not isinstance(lua, bool):
        loi.append(f"{vt}: nhan.lua_dao phải là true/false")
        return
    if n.get("chen_lenh_ai") and not lua:
        loi.append(f"{vt}: ca có chen_lenh_ai thì phải là lừa đảo (chèn lệnh là dấu hiệu lừa)")

    if lua:
        kid = n.get("kich_ban")
        if kid != "khac" and kid not in the:
            loi.append(f"{vt}: kich_ban '{kid}' không có trong kich-ban.yaml")
        elif kid in the and n.get("nhom") != the[kid]["nhom"]:
            loi.append(f"{vt}: nhom {n.get('nhom')} không khớp thẻ {kid} (nhóm {the[kid]['nhom']})")
        if n.get("buoc") not in {1, 2, 3, 4, 5}:
            loi.append(f"{vt}: lừa đảo thì buoc phải từ 1 đến 5")
        if not n.get("bang_chung"):
            loi.append(f"{vt}: lừa đảo thì cần ít nhất 1 bằng chứng")
        if n.get("co_lap") and kid in the and not the[kid]["co_lap"]:
            canh_bao.append(f"{vt}: gắn co_lap nhưng thẻ {kid} thường không cô lập — kiểm tra lại")
    else:
        for truong in ("nhom", "kich_ban", "buoc"):
            if n.get(truong) is not None:
                loi.append(f"{vt}: không lừa đảo thì {truong} phải để null")
        if n.get("co_lap"):
            loi.append(f"{vt}: không lừa đảo thì co_lap phải false")
        dn = n.get("de_nham_voi")
        if dn and dn not in the:
            loi.append(f"{vt}: de_nham_voi '{dn}' không có trong kich-ban.yaml")
        if not dn:
            canh_bao.append(f"{vt}: ca không lừa nên ghi de_nham_voi (dễ nhầm với thẻ nào)")

    for bc in n.get("bang_chung") or []:
        if not (isinstance(bc, list) and len(bc) == 2 and isinstance(bc[0], int)):
            loi.append(f"{vt}: bằng chứng phải có dạng [số thứ tự tin, \"trích nguyên văn\"]")
            continue
        i, trich = bc
        if not 0 <= i < len(ht):
            loi.append(f"{vt}: bằng chứng trỏ tới tin {i} không tồn tại")
        elif trich not in ht[i][1]:
            loi.append(f"{vt}: '{trich}' không có nguyên văn trong tin {i}")


for ten_tap, ds in tap.items():
    for ten_file, c in ds:
        kiem_ca(ten_file, c)

# ── Rò rỉ dev → test ─────────────────────────────────────
def dau_van_tay(c):
    return {chuan_hoa(t[1]) for t in c.get("hoi_thoai") or [] if len(chuan_hoa(t[1])) > 25}

tin_dev = set().union(*[dau_van_tay(c) for _, c in tap["dev"]]) if tap["dev"] else set()
for ten_file, c in tap["test"]:
    trung = dau_van_tay(c) & tin_dev
    if trung:
        loi.append(f"{ten_file}:{c['id']}: có tin nhắn trùng với tập dev (rò rỉ)")

# ── Thống kê ──────────────────────────────────────────────
def thong_ke(ten, ds):
    cas = [c for _, c in ds]
    if not cas:
        print(f"\n[{ten}] chưa có ca nào")
        return
    lua = [c for c in cas if c["nhan"]["lua_dao"]]
    print(f"\n[{ten}] {len(cas)} ca — lừa đảo {len(lua)}, không lừa {len(cas) - len(lua)} "
          f"({(len(cas) - len(lua)) / len(cas):.0%})")
    print("  nguồn :", dict(Counter(c["nguon"] for c in cas)))
    print("  nhóm  :", dict(sorted(Counter(c["nhan"]["nhom"] for c in lua).items())))
    print("  bước  :", dict(sorted(Counter(c["nhan"]["buoc"] for c in lua).items())))
    print("  cô lập:", sum(1 for c in lua if c["nhan"].get("co_lap")),
          "· chèn lệnh AI:", sum(1 for c in cas if c["nhan"].get("chen_lenh_ai")))
    phu = Counter(c["nhan"]["kich_ban"] for c in lua)
    thieu = [k for k in the if k not in phu]
    print(f"  phủ thẻ: {len(the) - len(thieu)}/{len(the)}" + (f" — thiếu: {', '.join(thieu)}" if thieu else ""))


thong_ke("dev", tap["dev"])
thong_ke("test", tap["test"])

cas_test = [c for _, c in tap["test"]]
if cas_test:
    print(f"\nTiến độ test so với mục tiêu {MUC_TIEU_TEST} ca:")
    dem = Counter(c["nguon"] for c in cas_test)
    for ng, tl in TI_LE_NGUON.items():
        can = round(MUC_TIEU_TEST * tl)
        print(f"  {ng:<10} {dem.get(ng, 0):>3}/{can}")
    kl = sum(1 for c in cas_test if not c["nhan"]["lua_dao"])
    print(f"  không lừa  {kl:>3}/{round(MUC_TIEU_TEST * TI_LE_KHONG_LUA)}")

print(f"\n{len(loi)} lỗi, {len(canh_bao)} cảnh báo")
for x in loi:
    print("  LỖI     ", x)
dem_cb = Counter(x.split(": ", 1)[1] for x in canh_bao)
for msg, so in dem_cb.items():
    print(f"  CẢNH BÁO  {msg} ({so} ca)")
sys.exit(1 if loi else 0)
