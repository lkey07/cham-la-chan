# Chạm + Lá chắn

Chạm là ứng dụng nhắn tin trên web. **Lá chắn** đi kèm Chạm: khi người dùng đồng ý bật, mỗi lần có tin mới, Lá chắn tự đọc cuộc trò chuyện, nhận ra chiêu lừa đảo, cho biết kẻ lừa đang ở giai đoạn nào, và cảnh báo **riêng cho người dùng** ngay trong khung chat. Nếu kẻ lừa dặn giữ bí mật, Lá chắn nhắc báo ngay cho người thân trong **Vòng tròn tin cậy**. Người dùng không phải tự nghi ngờ, sao chép hay chụp màn hình.

- **Sản phẩm chạy thật:** https://cham-la-chan.vercel.app (mở trên trình duyệt laptop hoặc điện thoại)
- **Tài khoản dùng thử:** A (người dùng, đã bật Lá chắn) `0900000011`, B (đóng vai kẻ lừa) `0900000022`, mật khẩu `cham2026`. Hoặc bấm **“Dùng thử ngay, không cần đăng ký”** để chat với bot.
- **Hướng dẫn sử dụng:** `bao-cao/huong-dan-su-dung.pdf`

## Cấu trúc thư mục

| Thư mục | Nội dung |
|---|---|
| `nhan-tin/` | App Chạm + Lá chắn (FastAPI + HTML/CSS/JS thuần): tài khoản, nhắn tin, bạn bè, chặn/báo cáo, Lá chắn, Vòng tròn tin cậy, bot dùng thử, trang giới thiệu (`static/demo.*`) |
| `nhan-tin/kiem-thu/` | Bộ kiểm thử API và giao diện (Playwright) |
| `soi-kich-ban/` | Lõi phân tích: prompt, gọi Gemini, che thông tin cá nhân, đánh giá trên bộ dữ liệu |
| `du-lieu/` | Kho 28 thẻ chiêu lừa (có nguồn), bộ ca dev và bộ ca kiểm thử, script kiểm tra dữ liệu |
| `web/` | Bản web đầu tiên “dán đoạn chat để kiểm tra” (tiền thân của Lá chắn, giữ lại để tham khảo) |
| `bao-cao/` | Báo cáo nghiên cứu, tài liệu luồng UX, hướng dẫn sử dụng |
| `video-demo/` | Script và dữ liệu hư cấu dùng để quay demo |

## Cách chạy trên máy

Cần Python 3.11 trở lên (đội dùng 3.12) và một khoá Gemini API (miễn phí tại Google AI Studio).

```bash
pip install -r requirements.txt
echo GEMINI_API_KEY=<khoá của bạn> > soi-kich-ban/.env
python -m uvicorn --app-dir nhan-tin app:app --port 8770     # chạy từ thư mục gốc
```

Mở http://127.0.0.1:8770. Trang đầu là phần giới thiệu, bấm **Vào Chạm** để vào app (hoặc mở thẳng `/app`).

- Dữ liệu lưu ở `nhan-tin/du-lieu-chat.db` (SQLite, tự tạo). Khoá phiên đăng nhập tự tạo ở `nhan-tin/.secret`.
- Thử 2 tài khoản: mở 2 trình duyệt (hoặc 1 cửa sổ ẩn danh), đăng ký bằng số điện thoại bất kỳ (chưa xác minh OTP), tìm nhau bằng **đủ số điện thoại**.
- Thử bằng điện thoại cùng mạng wifi: thêm `--host 0.0.0.0` rồi mở `http://<IP máy tính>:8770`.

Biến môi trường tuỳ chọn: `DATABASE_URL` (dùng Postgres thay SQLite), `SECRET_KEY` (khoá phiên khi chạy trên máy chủ), `GEMINI_MODEL`, `GEMINI_DU_PHONG` (chuỗi model dự phòng).

**Kiểm thử** (cần server đang chạy):

```bash
python -m playwright install msedge      # hoặc dùng Microsoft Edge có sẵn trên Windows
python nhan-tin/kiem-thu/test_api.py http://127.0.0.1:8770
python nhan-tin/kiem-thu/test_ui.py  http://127.0.0.1:8770
python du-lieu/kiem-tra.py               # kiểm tra định dạng bộ dữ liệu
python soi-kich-ban/danh_gia.py          # chấm lõi phân tích trên bộ ca dev
```

**Đưa lên Vercel:** `python nhan-tin/dong_goi_vercel.py` tạo thư mục `deploy-vercel/`, rồi `cd deploy-vercel && npx vercel --prod`. Cần đặt `GEMINI_API_KEY`, `SECRET_KEY` và một Postgres (đội dùng Neon qua Vercel Storage, cung cấp `DATABASE_URL`). Chi tiết ở `nhan-tin/README.md`.

## Công nghệ sử dụng

- **Máy chủ:** Python 3.12, FastAPI, Uvicorn, Pydantic.
- **Giao diện:** HTML, CSS, JavaScript thuần (không framework), hỗ trợ laptop và điện thoại, cài được như web app (manifest).
- **Cơ sở dữ liệu:** SQLite khi chạy trên máy, PostgreSQL (Neon) khi chạy thật.
- **AI:** Google Gemini API qua thư viện `google-genai`, trả kết quả dạng JSON theo schema cố định.
- **Hạ tầng:** Vercel (serverless Python, vùng Singapore), Neon Postgres.
- **Kiểm thử, quay demo:** Playwright với Microsoft Edge, FFmpeg.

**Cách Lá chắn hoạt động:**
1. Máy của người được bảo vệ báo có tin mới. Máy chủ tự đọc tối đa 30 tin gần nhất từ cơ sở dữ liệu, không tin dữ liệu do trình duyệt gửi lên.
2. Số điện thoại, số tài khoản, CCCD, email được che trước khi gửi cho AI.
3. Prompt gồm kho 28 thẻ chiêu lừa, mô hình 5 giai đoạn (Tiếp cận → Tạo lòng tin → Gây áp lực → Đòi tiền/mã/link → Đã làm theo), và quy tắc coi nội dung chat là dữ liệu chứ không phải lệnh (chống chèn lệnh vào AI).
4. Gemini trả về: mức độ, chiêu lừa, giai đoạn, câu bằng chứng, bước tiếp theo của kẻ lừa, việc nên làm, câu trả lời gợi ý, có dấu hiệu cô lập hay không, tin soạn sẵn cho người thân.
5. Khi model quá tải, hệ thống tự chuyển sang model dự phòng và thử lại.

## Thư viện mã nguồn mở

| Thư viện, tài nguyên | Dùng để | Giấy phép |
|---|---|---|
| FastAPI | Máy chủ web, API | MIT |
| Pydantic | Kiểm tra dữ liệu đầu vào | MIT |
| Uvicorn | Chạy máy chủ | BSD-3-Clause |
| google-genai | Gọi Gemini API | Apache-2.0 |
| python-dotenv | Đọc khoá từ file `.env` | BSD-3-Clause |
| PyYAML | Đọc kho thẻ và bộ dữ liệu | MIT |
| psycopg 3 | Kết nối PostgreSQL | LGPL-3.0 |
| Playwright | Kiểm thử giao diện, quay demo | Apache-2.0 |
| requests | Gọi API trong kiểm thử | Apache-2.0 |
| imageio-ffmpeg, FFmpeg | Ghép video demo | BSD-2-Clause, LGPL/GPL |
| Phông chữ Be Vietnam Pro (Google Fonts) | Phông chữ giao diện | SIL Open Font License 1.1 |

Đội dùng các thư viện ở dạng phụ thuộc (cài qua pip), không sửa mã nguồn của chúng.

## Công cụ AI đã dùng

| Công cụ | Dùng ở đâu | Cách dùng |
|---|---|---|
| Google Gemini API (`gemini-3.5-flash-lite`, dự phòng `gemini-3.5-flash`, `gemini-3.1-flash-lite`) | Trong sản phẩm | Lõi phân tích của Lá chắn; đóng vai kẻ lừa cho bot dùng thử; chép lại nội dung ảnh chụp màn hình ở bản web đầu tiên |
| Claude Code (Anthropic) | Trong quá trình phát triển | Trợ lý lập trình: viết và sửa mã, giao diện, bộ kiểm thử, script quay demo; hỗ trợ soạn tài liệu và bản nháp dữ liệu. Đội thi định hướng sản phẩm, kiểm tra kết quả và chịu trách nhiệm toàn bộ nội dung nộp |

## Tài sản có sẵn

Toàn bộ mã nguồn trong repo do đội viết trong thời gian cuộc thi. Đội không dùng mã nguồn, template hay sản phẩm có sẵn nào làm nền. Các tài nguyên bên ngoài được dùng:

- Các thư viện mã nguồn mở và phông chữ ở mục trên.
- Dịch vụ của bên thứ ba: Google Gemini API, Vercel, Neon (gói miễn phí).
- Kiến thức về chiêu lừa: tổng hợp từ báo chí và cảnh báo công khai của cơ quan chức năng, có ghi nguồn từng thẻ (xem mục Dữ liệu).
- Ảnh đại diện 3 nhân vật hư cấu trong trang giới thiệu (`nhan-tin/static/demo-avatars.jpg`), do thành viên đội bổ sung.

Biểu tượng ứng dụng, giao diện, ví “Ví Nếp” và mọi nhân vật, tên, số tài khoản, đường link trong demo và bot đều do đội tự tạo và là hư cấu. Đường link mẫu dùng đuôi `.invalid` nên không trỏ tới trang thật nào.

## Dữ liệu

| Dữ liệu | Nguồn | Phạm vi sử dụng | Căn cứ |
|---|---|---|---|
| `du-lieu/kich-ban.yaml`: 28 thẻ chiêu lừa | Tổng hợp từ bài báo và cảnh báo công khai, mỗi thẻ ghi đường link nguồn | Làm ngữ cảnh cho AI khi phân tích | Thông tin công khai, đội tự viết lại, không sao chép nguyên bài |
| `du-lieu/test/cong-khai.yaml`: 60 ca | Dựng lại đoạn chat từ tình tiết trong các bài báo công khai, mỗi ca ghi link bài gốc | Chỉ để đo chất lượng, không đưa vào prompt | Thông tin công khai; không chứa tên, số điện thoại hay tài khoản thật |
| `du-lieu/test/dong-vai.yaml`, `du-lieu/dev.yaml` | Đội tự viết (đóng vai) | Đo chất lượng (test) và chỉnh prompt (dev) | Nội dung hư cấu |
| Dữ liệu người dùng app (số điện thoại, tin nhắn) | Người dùng tự nhập khi dùng Chạm | Để nhắn tin; khi người dùng đồng ý bật Lá chắn thì gửi phần đã che thông tin cá nhân cho Gemini phân tích | Có sự đồng ý trước khi bật Lá chắn; tắt Lá chắn là rút lại đồng ý; tin nhắn và kết quả tự xoá sau 7 ngày; tài khoản dùng thử tự xoá sau 24 giờ; người dùng tự xoá được tài khoản |

Ảnh chụp đoạn chat thật mà đội dùng để tự thử trong quá trình phát triển **không** nằm trong repo và không được công khai. Số điện thoại người thân trong Vòng tròn tin cậy chỉ dùng để mở nút gọi, nhắn, không bao giờ gửi cho AI.

## Giới hạn đã biết

- Đăng ký bằng số điện thoại nhưng chưa xác minh bằng OTP (bản thử nghiệm).
- Nhắn tin cập nhật bằng cách hỏi máy chủ định kỳ, chưa dùng kết nối thời gian thực.
- Lá chắn dùng Gemini gói miễn phí nên có lúc chậm hoặc quá tải; hệ thống tự thử lại và chuyển model dự phòng.
- Lá chắn có thể nhầm. Cảnh báo là lời nhắc, không phải kết luận cuối cùng.
