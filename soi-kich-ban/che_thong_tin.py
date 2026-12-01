"""Che thông tin cá nhân NGAY TRÊN MÁY, trước khi đoạn chat được gửi tới bất kỳ API nào.

Che: dãy số dài từ 9 chữ số trở lên (số điện thoại, số tài khoản, CCCD), có thể cách bằng
khoảng trắng, dấu chấm, dấu gạch; và địa chỉ email. Số tiền (kèm đ, VND, k, triệu, tỷ...) được giữ
vì đó là tín hiệu quan trọng để nhận diện kịch bản.
"""
import re

_EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
# Chuỗi chữ số, cho phép 1 ký tự phân cách giữa các nhóm; lọc theo tổng số chữ số ở hàm thay.
_DAY_SO = re.compile(r"\+?\d(?:[\s.\-]?\d)+")
_DUOI_TIEN = re.compile(r"\s?(đ|₫|vnd|vnđ|k\b|nghìn|ngàn|triệu|tr\b|tỷ|usd|\$)", re.IGNORECASE)


def _thay_so(m: re.Match) -> str:
    chuoi = m.group(0)
    if sum(ch.isdigit() for ch in chuoi) < 9:
        return chuoi
    if _DUOI_TIEN.match(m.string, m.end()):
        return chuoi  # là số tiền, giữ nguyên
    chu_so = "".join(ch for ch in chuoi if ch.isdigit())
    if chu_so.startswith(("1900", "1800")):
        return chuoi  # tổng đài công khai, không phải dữ liệu cá nhân
    if chuoi.startswith("+"):
        # Giữ mã quốc gia: đầu số nước ngoài (vd. +212) là tín hiệu lừa đảo.
        ma_qg = re.match(r"\+\d{1,3}", chuoi).group(0)
        return f"{ma_qg} [số đã che]"
    return "[số đã che]"


def che(van_ban: str) -> str:
    van_ban = _EMAIL.sub("[email đã che]", van_ban)
    return _DAY_SO.sub(_thay_so, van_ban)


def che_hoi_thoai(hoi_thoai: list) -> list:
    return [[ai, che(noi_dung)] for ai, noi_dung in hoi_thoai]
