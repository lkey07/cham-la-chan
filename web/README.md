# Web demo Soi kịch bản

Trang một màn hình. Người dùng có ba cách đưa đoạn chat vào:
- dán chữ;
- kể lại cuộc gọi;
- thêm **ảnh chụp màn hình**: tối đa 4 ảnh, chọn file, kéo thả hoặc Ctrl+V. AI chép ảnh thành chữ trước, rồi mới soi.

Lần soi đầu tiên có bước **xin đồng ý**, nói rõ dữ liệu đi đâu.

Mỗi lần soi được lưu thành một **hồ sơ vụ việc** trên trình duyệt. Nút *Có tin nhắn mới* thêm tin vào hồ sơ và soi lại; trang báo kịch bản đã tiến thế nào (vd. bước 1 → 4) và liệt kê các lần soi.

Kết quả gồm:
- mức độ nguy hiểm, nhóm và tên kịch bản;
- tuyến 5 bước, đánh dấu "đang ở đây" và bước kẻ lừa sẽ làm tiếp;
- câu bằng chứng, được tô ngay trong đoạn chat;
- việc nên làm ngay và câu trả lời mẫu;
- khi phát hiện cô lập: thẻ **Vòng tròn tin cậy**, soạn sẵn tin gửi người thân (mở SMS hoặc sao chép để gửi Zalo).

Máy chủ che số điện thoại, số tài khoản, CCCD và email trước khi gửi AI. Máy chủ không lưu và không ghi log đoạn chat. Mỗi IP được tối đa 8 lượt/phút để giữ hạn mức Gemini miễn phí.

## Chạy trên máy

```bash
pip install -r web/requirements.txt
uvicorn web.app:app --port 8765          # chạy từ thư mục gốc dự án, key lấy từ soi-kich-ban/.env
```

Mở http://localhost:8765

## Đưa lên mạng (Hugging Face Spaces, miễn phí)

1. Chạy `python web/dong_goi.py` → tạo thư mục `deploy-hf/` gồm đúng 9 file cần thiết, không có `.env`.
2. Vào huggingface.co → **New Space** → đặt tên (vd. `soi-kich-ban`), SDK chọn **Docker** → *Blank*, Hardware **CPU basic (free)**, Public.
3. Tab **Files** → *Upload files* → kéo **toàn bộ nội dung** bên trong `deploy-hf/` vào (giữ cấu trúc thư mục), rồi Commit.
4. Tab **Settings** → **Variables and secrets** → *New secret*: `GEMINI_API_KEY` = key Gemini. Không dán key vào file nào.
5. Đợi build xong (2–4 phút). Link công khai có dạng `https://<tên-tài-khoản>-soi-kich-ban.hf.space`. Đây là link nộp cho Ban tổ chức.

Mỗi lần sửa code: chạy lại bước 1 rồi upload đè các file đã đổi.

**Lưu ý**: Space miễn phí "ngủ" sau 48 giờ không có ai truy cập. Lần mở đầu sau đó mất khoảng 30 giây để thức dậy. Trước ngày chấm và trước chung kết 11/12, hãy tự mở link một lần.
