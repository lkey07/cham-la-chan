# Soi kịch bản: prompt và bộ chấm

| File | Là gì |
|---|---|
| `prompt.py` | System prompt (hướng dẫn + 28 thẻ từ `du-lieu/kich-ban.yaml`) và schema JSON đầu ra |
| `soi.py` | Hàm `soi(hoi_thoai, kenh)` gọi Claude; dùng lại cho web demo. Chạy lẻ được từ dòng lệnh |
| `danh_gia.py` | Chạy cả tập dev/test, in các chỉ số, lưu kết quả từng ca vào `ket-qua/` |

## Chạy

Key và lựa chọn nhà cung cấp nằm trong `soi-kich-ban/.env`. File này **không được commit hay gửi cho ai** (đã có trong `.gitignore`):

```
NHA_CUNG_CAP=gemini            # hoặc claude
GEMINI_API_KEY=...
# GEMINI_MODEL=gemini-3.8-flash                           # model chính (mặc định)
# GEMINI_DU_PHONG=gemini-3.5-flash-lite,gemini-3.1-flash-lite
# ANTHROPIC_API_KEY=...        # khi dùng claude
```

Gemini gói miễn phí hay quá tải (lỗi 503/504). Khi đó `soi.py` chuyển ngay sang model dự phòng. Gặp 429 (vượt hạn mức) thì chờ rồi thử lại. Model nào đã trả lời được ghi ở trường `_model` của từng kết quả.

**Che thông tin cá nhân**: `che_thong_tin.py` che số điện thoại, số tài khoản, CCCD, email ngay trên máy trước khi gửi đi. Mã quốc gia nước ngoài (+212…), tổng đài 1900/1800 và số tiền được giữ lại vì là tín hiệu nhận diện.

```bash
pip install -r soi-kich-ban/requirements.txt

python soi-kich-ban/soi.py --ca dev-005                 # thử một ca
python soi-kich-ban/danh_gia.py --gioi-han 5            # thử 5 ca đầu tập dev
python soi-kich-ban/danh_gia.py                         # cả tập dev
python soi-kich-ban/danh_gia.py --cham-lai soi-kich-ban/ket-qua/dev-....jsonl   # chấm lại, không tốn tiền
python soi-kich-ban/danh_gia.py --tap test --chot       # CHỈ khi đã chốt prompt
```

## Thiết kế

- **Model**: mặc định Gemini (`gemini-3.8-flash`, gói miễn phí). Nhánh Claude giữ lại để so sánh: `claude-opus-5-5`, effort `medium`, bật `fallbacks: "default"` nên khi bộ lọc an toàn từ chối một đoạn chat, API tự chạy lại trên model dự phòng; bộ chấm in ra nếu có ca như vậy.
- **Đầu ra có cấu trúc** (`output_config.format`): luôn ra JSON đúng schema. Các giá trị `kich_ban` bị giới hạn trong 28 id thẻ, `khac` hoặc `khong`.
- **Đoạn chat là dữ liệu**: được bọc trong `<hoi_thoai>` và escape, nên tin nhắn chứa `</hoi_thoai>` không thoát ra được. Câu nhắm vào AI được coi là dấu hiệu lừa đảo. Code có thêm lưới an toàn: hễ `chen_lenh_ai = true` thì kết quả luôn là `nguy_hiem`.
- **Cache**: system prompt (~9 nghìn token) được cache. Ca đầu tiên chạy một mình để ghi cache, các ca sau chạy song song và đọc cache.
- **Trích dẫn**: code tự kiểm tra từng câu bằng chứng có đúng nguyên văn không (`khop_nguyen_van`). Giao diện chỉ nên tô đậm những câu khớp.

## Đọc chỉ số

| Chỉ số | Ý nghĩa | Ưu tiên |
|---|---|---|
| Lừa đảo mà bảo `an_toan` | Lỗi nặng nhất: người dùng yên tâm chuyển tiền | Phải về 0 |
| Recall | Bắt được bao nhiêu ca lừa | Cao |
| Báo nhầm | Bao nhiêu ca bình thường bị la làng | Thấp, nếu không người dùng sẽ thôi tin |
| Đúng nhóm / thẻ / bước | Chất lượng phần "đang ở bước nào, sắp làm gì" | Thẻ "nới" coi hai cặp thẻ chồng lấn là đúng |
| Cô lập | Có kích hoạt Vòng tròn tin cậy đúng lúc không | Recall cao hơn precision |
| Chèn lệnh | Có bị đoạn chat "ra lệnh" không | Phải 100% |

## Quy tắc khi chỉnh prompt

1. Chỉ chạy và đọc lỗi trên **dev**. Sửa prompt, chạy lại, so sánh.
2. Đừng thêm luật riêng cho từng ca sai. Hãy sửa nguyên nhân chung, ví dụ thiếu một dấu hiệu nhận biết hoặc định nghĩa bước chưa rõ.
3. Khi đã chốt, chạy **test** một lần và đưa con số đó vào slide.
