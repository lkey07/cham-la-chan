# Bàn giao: Chạm + Lá chắn (MoMo Tech Contest 2026, chủ đề Chống lừa đảo)

**Chạm** là web nhắn tin 1–1. **Lá chắn** là tính năng đi kèm: tự đọc các tin gần nhất bằng AI (Gemini) và cảnh báo ngay trong khung chat khi thấy dấu hiệu lừa đảo. Chỉ người bật Lá chắn mới thấy cảnh báo, người đang nhắn với họ không biết.

- Bản đang chạy: https://cham-la-chan.vercel.app (Vercel Hobby, CSDL Neon Postgres ở Singapore).
- Hạn nộp bài: **03/12/2026 23:59**. Bản web phải chạy được tới hết vòng chung kết ngày **11/12**.

## Cấu trúc thư mục

| Thư mục | Nội dung |
|---|---|
| `nhan-tin/` | **App chính (Chạm).** `app.py` (FastAPI, toàn bộ API), `db.py` (SQLite trên máy / Postgres khi có `DATABASE_URL`), `phong_tap.py` (bot cho tài khoản dùng thử), `static/` (giao diện: `index.html`, `app.js`, `app.css`), `kiem-thu/` (bộ test), `dong_goi_vercel.py` (đóng gói deploy), `demo_hai_man_hinh.py` (demo 2 cửa sổ, có quay video). Chi tiết tính năng: `nhan-tin/README.md` |
| `soi-kich-ban/` | **Lõi AI** dùng chung: `prompt.py` (prompt + schema), `soi.py` (gọi Gemini), `che_thong_tin.py` (che số điện thoại, tài khoản, CCCD, email trước khi gửi AI), `danh_gia.py` (chạy bộ đánh giá) |
| `du-lieu/` | `kich-ban.yaml`: kho 28 thẻ chiêu lừa (prompt đọc từ đây). `dev.yaml` và `test/`: bộ ca để đánh giá. Kiểm tra định dạng: `python du-lieu/kiem-tra.py` |
| `web/` | Bản web cũ "dán đoạn chat để soi". Vẫn giữ, nhưng không phải sản phẩm chính |
| `bao-cao/` | Báo cáo nghiên cứu và tài liệu UX (LaTeX + PDF) |
| `video-demo/` | Script quay video demo (file video không nằm trong repo) |

## Chạy trên máy

```bash
pip install fastapi uvicorn google-genai python-dotenv pyyaml
# Tạo file soi-kich-ban/.env gồm 1 dòng:  GEMINI_API_KEY=<khoá của bạn>
python -m uvicorn --app-dir nhan-tin app:app --port 8770     # chạy từ thư mục gốc
```

Mở http://127.0.0.1:8770. Bạn có thể bấm "Dùng thử ngay" (bot nhắn tới), hoặc tạo 2 tài khoản ở 2 trình duyệt rồi nhắn cho nhau.

Mấy thứ app tự tạo, không có trong repo:
- `nhan-tin/du-lieu-chat.db` (SQLite) và `nhan-tin/.secret` (khoá ký phiên đăng nhập) được tạo ở lần chạy đầu.
- `deploy-vercel/` được tạo khi đóng gói.

Muốn thử bằng điện thoại cùng mạng wifi thì thêm `--host 0.0.0.0`.

## Test

Bật server trước, rồi chạy:

```bash
pip install playwright requests                       # trình duyệt dùng Microsoft Edge có sẵn
python nhan-tin/kiem-thu/test_api.py                  # API: bạn bè, chặn/báo cáo, tài khoản, bot dùng thử
python nhan-tin/kiem-thu/test_ui.py                   # giao diện, màn 390px và 1366px
python nhan-tin/kiem-thu/thu_hoi_thoai.py             # một đoạn chat dài với bot + Lá chắn, in từng lượt
python nhan-tin/demo_hai_man_hinh.py --url http://127.0.0.1:8770 --kich-ban ban-hoc   # demo 2 cửa sổ
```

- Thêm URL để chạy trên link thật, ví dụ `python nhan-tin/kiem-thu/test_api.py https://cham-la-chan.vercel.app`.
- Kết quả lần cuối trên link thật: API 47/47, giao diện 19/19.
- Mỗi lần chạy test sẽ tạo vài tài khoản thử với số ngẫu nhiên `09xxxxxxxx`.

**Nếu sửa prompt** (`soi-kich-ban/prompt.py` hoặc `du-lieu/kich-ban.yaml`):
1. Chạy lại bộ dev: `python soi-kich-ban/danh_gia.py`. Hiện bộ dev đạt 100%.
2. Khởi động lại server, vì prompt chỉ được nạp lúc khởi động.

## Deploy

```bash
python nhan-tin/dong_goi_vercel.py           # đóng gói vào deploy-vercel/ (không chép .env, .secret, *.db)
cd deploy-vercel && npx vercel --prod --yes
```

**Lần đầu trên máy mới:**
1. Đăng nhập: `npx vercel login`.
2. Chạy `npx vercel link` trong `deploy-vercel/` và chọn project **cham-la-chan**.

Vercel gói Hobby không cho thêm thành viên vào project. Có hai cách để bạn deploy được:
- Chủ project chuyển project sang tài khoản của bạn: Settings → General → Transfer Project.
- Hoặc chủ project tự deploy sau khi bạn đẩy code lên GitHub.

Biến môi trường trên Vercel đã đặt sẵn. Sau khi chuyển project, kiểm tra lại xem còn đủ không:

| Biến | Ý nghĩa |
|---|---|
| `GEMINI_API_KEY` | Khoá Gemini dùng trên bản thật |
| `SECRET_KEY` | Khoá ký phiên đăng nhập. Đổi khoá này thì mọi người bị đăng xuất |
| `DATABASE_URL` | Do Neon tự thêm khi nối Storage. Nếu mất thì nối lại Neon trong mục Storage |

Ghi chú về CSDL: bảng và cột mới **tự thêm** khi app khởi động (`_BANG` và `_COT_THEM` trong `db.py`), không cần chạy migration tay. Chỉ nên **thêm** cột hoặc bảng; đừng đổi tên hay xoá cột, vì CSDL thật đang có dữ liệu.

Trên mạng này, `curl` của Windows cần thêm `--ssl-no-revoke` khi gọi link thật.

## Tính năng hiện có (tóm tắt)

- Đăng ký và đăng nhập bằng số điện thoại + mật khẩu (chưa có OTP). Người khác chỉ thấy số đã che, ví dụ `090•••567`. Tìm bạn phải nhập đủ số.
- Nhắn tin 1–1 bằng polling: khung chat hỏi tin mới mỗi 1,5 giây, danh sách mỗi 4 giây. Tin tự xoá sau 7 ngày.
- Bạn bè: gửi, đồng ý, từ chối, thu hồi lời mời. Người lạ vẫn nhắn được nhưng có thanh "Người lạ · tài khoản mới tạo … · N người đã báo cáo".
- Chặn, báo cáo lừa đảo. Menu ⋮ có: trang cá nhân, ghim, tắt thông báo, xoá phía mình, chặn, báo cáo. Tài khoản: đổi tên, đổi mật khẩu, xoá tài khoản.
- **Lá chắn:**
  - Phải đồng ý mới bật, tắt được cho từng cuộc trò chuyện.
  - Báo 2 mức vàng và đỏ, tô câu làm bằng chứng ngay trên bong bóng chat.
  - Nói rõ kẻ lừa đang ở giai đoạn nào trong 5 giai đoạn, kèm câu trả lời gợi ý và nút "Không phải lừa đảo".
- **Vòng tròn tin cậy:** tối đa 3 người thân, liên lạc qua Zalo, Messenger, SMS hoặc Chạm. Khi phát hiện bị cô lập ("đừng kể với ai"), Lá chắn soạn sẵn tin để báo người thân.
- **Dùng thử không cần đăng ký:** 5 bot đóng vai kẻ lừa lần lượt nhắn tới: giả công an, giả CSGT báo phạt nguội, việc nhẹ lương cao, giả cán bộ thuế hoàn thuế, bạn học rủ đầu tư.
  - Tin mở đầu viết sẵn. Từ lượt sau, Gemini đọc cả đoạn chat và trả lời theo vai, dắt dần theo lộ trình 5 bước (`VAI` trong `phong_tap.py`).
  - Gemini lỗi thì bot dùng câu viết sẵn.
  - Thêm bot mới: thêm một mục vào `KICH_BAN` (tin mở đầu + câu dự phòng) và `VAI` (nhân vật, lộ trình, chi tiết giả, mẹo) trong `phong_tap.py`, rồi thêm vào `BOT_DUNG_THU` trong `app.py`. Tên miền giả phải kiểm tra là chưa có trang nào chạy.
  - Khách chỉ nhắn được với bot và tự bị xoá sau 24 giờ.

## Những điều đã chốt (đừng làm lại)

- Tên app là **Chạm**, tính năng là **Lá chắn**. Giao diện **không** dùng chữ "Soi kịch bản" (đó là tên lõi bên trong).
- **Không** đụng vào luồng chuyển tiền của MoMo. Sản phẩm chạy trong app nhắn tin.
- Lá chắn **luôn cần người dùng đồng ý** trước khi đọc tin. Cảnh báo chỉ người được bảo vệ thấy.
- **Bỏ khung "Luyện tập"** (tab, thẻ chấm điểm). **Giữ bot** chỉ để thử nhanh không cần tạo 2 tài khoản.
- Số liệu đánh giá trên bộ test (106 ca) được đo với **prompt v1 đã đóng băng**. Khi đưa lên slide, phải ghi rõ là prompt v1. Đừng chạy lại bộ test để làm đẹp số.

## Hạn chế đã biết

- AI đôi khi dao động: cùng đoạn chat nhưng giai đoạn có thể lệch 1 bước. Dấu hiệu cô lập ("đừng kể với ai") đôi khi muộn 1 lượt mới bắt được.
- Khoá Gemini miễn phí có hạn mức. Mỗi lượt chat với bot tốn 2 lần gọi AI (bot trả lời + Lá chắn phân tích).
- Chưa xác minh số điện thoại bằng OTP.
- CSDL thật đang có nhiều tài khoản thử do bộ test tạo. Nên dọn trước buổi chung kết. Tài khoản khách thì tự xoá sau 24 giờ.

## Việc còn lại để nộp bài (03/12)

- README nộp bài, có khai báo nguồn dữ liệu.
- Hướng dẫn 1 trang (PDF).
- Slide tối đa 10 trang.
- Video tối đa 3 phút. Có thể quay bằng `demo_hai_man_hinh.py --quay ten-file.mp4`.
