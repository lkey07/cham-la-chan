# Chạm: web nhắn tin có Lá chắn chống lừa đảo

Hai người nhắn tin với nhau như Messenger hay Zalo, trên máy tính hoặc điện thoại. Nếu một người đã **đồng ý và bật Lá chắn**, mỗi khi có tin mới, lõi `soi-kich-ban/` sẽ tự phân tích cuộc trò chuyện. Khi thấy dấu hiệu lừa đảo, chỉ người đó thấy cảnh báo ngay trong khung chat. Người dùng không phải copy-paste hay chụp ảnh gì.

## Chạy trên máy

```bash
pip install fastapi uvicorn google-genai python-dotenv pyyaml
python -m uvicorn --app-dir nhan-tin app:app --port 8770      # chạy từ thư mục gốc dự án
```

Mở http://127.0.0.1:8770, tạo 2 tài khoản ở 2 trình duyệt (hoặc một cửa sổ ẩn danh). Đăng ký bằng số điện thoại (số giả cũng được, vd. 0901234567), rồi tìm nhau bằng **đủ số điện thoại** (không tìm theo một phần số). Bản thử nghiệm chưa xác minh số bằng OTP.
Muốn thử bằng điện thoại cùng mạng wifi thì thêm `--host 0.0.0.0` và mở `http://<IP máy tính>:8770`.

Trên máy, dữ liệu lưu ở `nhan-tin/du-lieu-chat.db` (SQLite), khoá phiên đăng nhập ở `nhan-tin/.secret`. Khoá Gemini lấy từ `soi-kich-ban/.env`.

## Tính năng app nhắn tin

- **Bạn bè**: gửi, đồng ý, từ chối hoặc thu hồi lời mời; huỷ kết bạn. Tab Bạn bè hiện số lời mời mới.
  - Người lạ vẫn nhắn được (giống Zalo, vì đây chính là cách kẻ gian tiếp cận).
  - Khi người lạ nhắn, khung chat hiện thanh **"Người lạ · tài khoản mới tạo 2 giờ trước · N người đã báo cáo lừa đảo"**, kèm nút Kết bạn và Chặn. Thanh này không hiện với bạn bè hay người trong Vòng tròn tin cậy.
- **Chặn và báo cáo**:
  - Người bị chặn không nhắn, mời kết bạn hay tìm thấy mình được nữa.
  - Báo cáo là chặn kèm ghi nhận lừa đảo. Người khác nhận tin từ tài khoản đó sẽ thấy số lượt báo cáo.
  - Bảng cảnh báo đỏ của Lá chắn có sẵn nút "Chặn và báo cáo".
- **Menu ⋮ trong đoạn chat**: trang cá nhân (ngày tham gia, quan hệ, số báo cáo), ghim lên đầu, tắt thông báo, xoá cuộc trò chuyện (chỉ phía mình), chặn, báo cáo.
- **Tài khoản** (trong Cài đặt): đổi tên hiển thị, đổi mật khẩu, xoá tài khoản (cần mật khẩu).

## Dùng thử không cần đăng ký (bot)

Màn đăng nhập có nút **"Dùng thử ngay, không cần đăng ký"**. Nút này giúp thử nhanh Lá chắn mà không cần tạo 2 tài khoản.

- Bấm vào sẽ tạo một tài khoản khách và hỏi đồng ý bật Lá chắn.
- Sau đó 5 tài khoản mẫu (bot) lần lượt nhắn tới như người lạ thật:

  | Bot | Chiêu |
  |---|---|
  | Thượng uý Trần Văn Hùng | giả công an |
  | Thảo Vy · Tuyển CTV | việc nhẹ lương cao |
  | Ngọc Hân | bạn học IELTS rủ đầu tư vàng |
  | Cục CSGT · Phạt nguội | giả CSGT báo phạt nguội, nộp qua trang giả `dichvucong-csgt.info` |
  | Cán bộ thuế Lê Minh Tuấn | giả cán bộ thuế báo được hoàn thuế, dụ cài app eTax giả (APK) từ `etax-mobile-gdt.com` |

- **Bot đọc tin và trả lời bằng AI** (Gemini, cùng khoá với Lá chắn). Vai và lộ trình 5 bước của từng chiêu nằm trong `VAI` của `nhan-tin/phong_tap.py`.
  - Tin mở đầu viết sẵn để bot nhắn tới ngay.
  - Từ lượt sau, AI đọc cả đoạn chat, trả lời đúng điều người dùng hỏi, rồi khéo léo dắt dần qua các bước (làm quen → tạo lòng tin → gây áp lực → đòi tiền/mã → đòi thêm).
  - Bị nghi ngờ thì bot chối hoặc trấn an như kẻ lừa thật. Bị từ chối dứt khoát thì bot bỏ đi. Chặn bot thì bot im luôn.
  - Bot chỉ dùng các số tài khoản và đường link giả đã cho sẵn.
  - Tin của người dùng được che số điện thoại, tài khoản, CCCD, email trước khi gửi AI, giống Lá chắn.
- Mỗi vai có thể có thêm **mẹo thuyết phục** (`meo` trong `VAI`), ngoài phần "lừa cho khôn" chung cho mọi bot: tạo vẻ chính thống bằng chi tiết cụ thể, nói trước để chặn nghi ngờ, và khi bị nghi thì đưa "cách tự kiểm tra" vẫn dẫn về link giả.
- Các tên miền giả đã được kiểm tra là chưa có trang nào chạy, để không vô tình trỏ người dùng tới trang lừa thật. Link trong Chạm chỉ hiện dạng chữ, không bấm được. Khi thêm link mới, hãy kiểm tra tên miền chưa có trang nào chạy trước khi dùng.
- **Luồng một lượt:**
  1. Người dùng gửi tin, bot báo "Đã xem".
  2. Sau khoảng 1,5 giây không nhắn thêm, trình duyệt gọi `POST /api/hoi-thoai/{id}/bot`. Máy chủ nhận việc bằng cập nhật có điều kiện, nên hai tab không gọi AI hai lần.
  3. Bot hiện "đang soạn tin" trong lúc AI soạn.
  4. Câu trả lời được xếp hàng, rồi gửi từng bong bóng với độ trễ như đang gõ.
- **Nếu AI lỗi hoặc hết hạn mức**, bot dùng câu viết sẵn (`luot`, `bi_nghi`) để không bao giờ im lặng.
- **Chi phí:** mỗi lượt chat với bot tốn thêm 1 lần gọi Gemini, ngoài lần Lá chắn phân tích.
- Menu ⋮ trong đoạn chat với bot có mục **"Bắt đầu lại đoạn chat"** để test lại từ đầu.
- Giới hạn của tài khoản khách:
  - Chỉ nhắn được với bot, không tìm hay nhắn được người thật.
  - Tự xoá sau 24 giờ.
- Tin của bot được gửi khi trình duyệt hỏi tin mới (polling), nên chạy được trên Vercel mà không cần tiến trình nền.

## Luồng Lá chắn

1. Người dùng đồng ý và bật Lá chắn. Có thể tắt cho từng cuộc trò chuyện, và tắt Lá chắn cũng là rút lại đồng ý.
2. Khi bên kia nhắn và ngừng khoảng 2,5 giây, trình duyệt của người được bảo vệ gọi `POST /api/hoi-thoai/{id}/phan-tich`. Máy chủ tự đọc 30 tin gần nhất từ CSDL (không tin dữ liệu do trình duyệt gửi), che thông tin cá nhân rồi gọi `soi()`.
3. Kết quả được lưu theo người dùng nên tải lại trang vẫn thấy, và dùng để hiện "Bước 2 → 4". Mỗi người tối đa 8 lần phân tích mỗi phút. Không có tin mới thì không gọi lại AI.
4. Giao diện:
   - Mức "cần để ý" hiện bảng vàng, mức "có dấu hiệu lừa đảo" hiện bảng đỏ.
   - Câu bằng chứng được tô ngay trên bong bóng chat.
   - Câu trả lời gợi ý: bấm vào là điền sẵn vào ô nhắn.
   - Khi phát hiện bị cô lập, bảng cảnh báo có khối **Vòng tròn tin cậy** (xem dưới).
5. Có nút "Không phải lừa đảo": ẩn cảnh báo cho tới khi mức độ hoặc bước tăng lên, và ghi lại phản hồi.

## Vòng tròn tin cậy

Tối đa 3 người, xếp theo thứ tự ưu tiên. Mỗi người có:

- tên gọi
- số điện thoại
- kênh người đó hay dùng: Zalo, Messenger, SMS hoặc Chạm
- cách người dùng xưng hô với họ (con, em, mình…)

Người thân **không cần có tài khoản Chạm**. Số của họ chỉ dùng để mở nút gọi hoặc nhắn tin, không gửi cho AI. Cài đặt có nút "Gửi thử" để báo trước cho người thân biết.

Khi Lá chắn phát hiện bị cô lập:

- Bảng cảnh báo hiện nút **Gọi** (chỉ trên điện thoại), nút **Nhắn [kênh] cho [tên]**, và **Cách khác** (mọi kênh, mọi người).
- Tin do AI soạn được đổi xưng hô ("Mẹ ơi, … gọi cho con…"), và người dùng sửa được trước khi gửi.
- Nếu đoạn chat không hề nhắc tới Zalo hay Messenger, máy chủ bỏ tên kênh mà AI tự đoán khỏi tin gửi người thân.

| Kênh | Cách làm |
|---|---|
| Gọi | `tel:` |
| SMS | `sms:<số>?&body=<tin>`, tự điền nội dung |
| Zalo | Sao chép tin rồi mở `https://zalo.me/<số>` (Zalo không cho điền sẵn tin) |
| Messenger | Bảng chia sẻ của điện thoại (`navigator.share`, cần HTTPS). Không có thì sao chép tin rồi mở messenger.com |
| Chạm | Gửi thẳng trong app |

Sau khi bấm, bảng ghi "✓ Đã liên lạc Mẹ (Zalo lúc 14:05)" (lưu trên máy) và gợi ý người tiếp theo.

App chat dùng `gemini-3.5-flash-lite` làm model chính, giống model đã dùng để đo số liệu đánh giá. Mỗi lần gọi tối đa 30 giây. Có thể đổi qua biến `GEMINI_MODEL`.

## Deploy lên Vercel (gói Hobby, miễn phí)

```bash
npx vercel login                      # 1. đăng nhập (mở trình duyệt)
python nhan-tin/dong_goi_vercel.py    # 2. đóng gói vào deploy-vercel/ (không có .env, .secret, .db)
cd deploy-vercel && npx vercel        # 3. tạo project, bản deploy đầu
```

4. Trên vercel.com, vào project, chọn **Storage → Create Database → Neon (Postgres)**, rồi **Connect** vào project. Vercel sẽ tự thêm `DATABASE_URL`.
5. Vào **Settings → Environment Variables** và thêm:
   - `GEMINI_API_KEY`
   - `SECRET_KEY`: một chuỗi ngẫu nhiên, tạo bằng `python -c "import secrets; print(secrets.token_hex(32))"`
6. Chạy `npx vercel --prod`.

Lưu ý khi chạy trên Vercel:

- Trao đổi tin dùng cơ chế hỏi lại liên tục (polling): khung chat đang mở hỏi 1,5 giây một lần, danh sách hỏi 4 giây một lần. Không cần WebSocket.
- Neon gói miễn phí sẽ tạm ngủ khi không dùng. Lần mở đầu tiên sau đó chậm vài giây.
- Nếu thiếu `DATABASE_URL` hoặc `SECRET_KEY`, app báo lỗi ngay chứ không chạy sai âm thầm.

## Demo dành cho ban giám khảo

Link cho BGK: [Trải nghiệm Chạm và Lá chắn](https://cham-la-chan.vercel.app). Chưa đăng nhập thì trang chủ `/` mở phần demo trước; nút **Vào Chạm thử với bot** dẫn vào app tại `/app`. Đã đăng nhập (kể cả khách dùng thử) thì `/` vào thẳng app. `/demo` luôn mở phần demo; màn hình đăng nhập có link **Xem lại phần giới thiệu** quay về đó.

Khi chạy local: `http://127.0.0.1:8770` (demo) và `http://127.0.0.1:8770/app` (app).

1. Từ tổng quan Ví Nếp, bấm **Chuyển khoản mẫu** → **Xác nhận giao dịch mẫu**. Sau khi biên nhận 5.000.000đ hiện ra, bấm **Xem điều vừa xảy ra** để mở phần giải thích. Nút **Bỏ qua** mở phần giải thích ngay từ bất kỳ bước nào.
2. Trong **Hộp thư mô phỏng**, thử các tình huống mạo danh công an báo phạt nguội, giao hàng báo hoàn phí và tuyển cộng tác viên. Nút **Mở link mẫu** chỉ mở phần mô tả hậu quả và dấu hiệu nhận biết trong cùng trang.
3. Bấm **Vào Chạm thử với bot** → **Dùng thử ngay** → **Đồng ý và bật**. Mở cuộc trò chuyện mẫu Cục CSGT hoặc Thượng uý, rồi mở cảnh báo Lá chắn để xem bằng chứng, giai đoạn và gợi ý xử lý. Có thể trả lời “Tôi tự kiểm tra qua kênh chính thức được không?” để xem hội thoại tiếp diễn.

Tin mời BGK có thể gửi cùng link:

> Kính mời Ban Giám khảo trải nghiệm demo Chạm và Lá chắn tại https://cham-la-chan.vercel.app. Phần mở đầu có một tình huống giao dịch mô phỏng. Sau đó, Quý Ban có thể dùng thử Lá chắn cùng các bot mà không cần đăng ký tài khoản.

Các tình huống trong hộp thư dựa trên cảnh báo công khai về [mạo danh công an báo phạt nguội](https://www.bocongan.gov.vn/bai-viet/canh-bao-thu-doan-gia-danh-co-quan-cong-an-gui-tin-nhan-phat-nguoi-kem-duong-link-gia-mao-de-lua-dao-chiem-doat-tai-san-1788945012), [lừa đảo trong giao dịch mua hàng online](https://hvktcnan.bocongan.gov.vn/TrangChu/tin-tuc/2175-tinh-trang-lua-dao-truc-tuyen-hien-nay-va-nhung-van-de-dat-ra-doi-voi-luc-luong-cong-an-trong-cong-tac-phong-chong-toi-pham-lua-dao-truc-tuyen.html) và [tuyển cộng tác viên online](https://congan.vinhlong.gov.vn/canh-bao-phuong-thuc-thu-doan-cua-toi-pham/canh-giac-voi-thu-doan-lua-dao-tuyen-cong-tac-vien-online-7497.html).
