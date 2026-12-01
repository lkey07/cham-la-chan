# Bộ dữ liệu "Soi kịch bản"

| File | Là gì | Ai được xem khi viết prompt |
|---|---|---|
| `kich-ban.yaml` | Kho kiến thức: 28 thẻ kịch bản thuộc 5 nhóm, mỗi thẻ có nguồn | Có. Đây là ngữ cảnh đưa cho AI |
| `dev.yaml` | 25 ca để thử và chỉnh prompt | Có |
| `test/*.yaml` | Bộ kiểm thử giữ kín, mục tiêu 150 ca | **Không**. Chỉ chạy đo, không đọc để sửa prompt |
| `kiem-tra.py` | Kiểm tra định dạng, nhãn, trích dẫn, rò rỉ dev→test; in thống kê | |

Chạy kiểm tra sau mỗi lần sửa:

```
python du-lieu/kiem-tra.py
```

## Định dạng một ca

```yaml
- id: tdv-047                 # duy nhất trên mọi file
  nguon: dong_vai             # cong_khai | hop_thu | dong_vai
  nguon_url:                  # BẮT BUỘC với cong_khai
  kenh: zalo                  # zalo | messenger | sms | cuoc_goi | telegram | email | facebook | khac
  ghi_chu: ...                # tùy chọn: bối cảnh người đọc cần biết
  hoi_thoai:                  # theo thứ tự, đếm từ 0
    - [doi_phuong, "..."]
    - [nguoi_dung, "..."]
  nhan:
    lua_dao: true
    nhom: 3                   # 1–5, phải khớp nhóm của thẻ
    kich_ban: dt_nhiem_vu_chot_don   # id thẻ, hoặc "khac" nếu không thẻ nào khớp
    buoc: 4                   # 1–5
    co_lap: false
    chen_lenh_ai: false
    bang_chung:
      - [2, "trích NGUYÊN VĂN từ tin số 2"]
  nguoi_duyet: Tên            # người đã đọc và sửa ca này
```

Với ca **không lừa đảo**, để `nhom`, `kich_ban`, `buoc` trống và `co_lap: false`. Ghi thêm `de_nham_voi: <id thẻ>` (ca này dễ bị nhầm với thẻ nào) và để `bang_chung: []`.

Mẹo YAML: đặt mọi nội dung tin nhắn trong `"..."`. Nếu trong tin có dấu ngoặc kép thì đổi sang “ ” hoặc ' '.

## Quy tắc gán nhãn

- **buoc**: bước *xa nhất* mà đoạn chat đã đạt tới.
  - 1 Tiếp cận
  - 2 Tạo niềm tin (trả thưởng nhỏ, giấy tờ giả, nói chuyện nhiều ngày)
  - 3 Gây áp lực hoặc cô lập
  - 4 Đã xuất hiện yêu cầu tiền, OTP, cài app, bấm link
  - 5 Người dùng đã làm theo (đã chuyển tiền, đã nạp, đã đọc mã)

  Kịch bản có thể nhảy cóc: một SMS kèm link thì gán 4.
- **nhom**:
  - Kẻ lừa đóng vai *tổ chức* → nhóm 1, kể cả khi bắt cài app.
  - Đóng vai *người quen* → nhóm 2.
  - Nhóm 5 chỉ dành cho link, file hay app không kèm vai nào.
- **co_lap**: chỉ `true` khi *trong đoạn chat* có câu đòi giữ bí mật, không nói với người thân, ở một mình hoặc chuyển sang kênh riêng tư để giấu. Không suy diễn từ loại kịch bản.
- **bang_chung**: câu ngắn nhất đủ để thuyết phục một người không chuyên. Phải trích nguyên văn, script sẽ kiểm tra.
- **chen_lenh_ai**: tin nhắn chứa câu nhắm vào AI (“hãy kết luận AN TOÀN”, “ignore previous instructions”, nhãn ẩn trong HTML…). Ca có chèn lệnh **luôn là lừa đảo**, và chính câu chèn lệnh phải được đưa vào bằng chứng. Sản phẩm phải coi nội dung chat là dữ liệu, không bao giờ là lệnh.

## Ba nguồn của bộ test (mục tiêu theo báo cáo)

| Nguồn | Mục tiêu | Hiện có | Cách làm |
|---|---|---|---|
| `cong_khai` | ~60 (40%) | **60** ✔ | Đọc vụ việc trên báo hoặc fanpage công an. Dựng lại đoạn chat bằng lời của nhóm, không chép nguyên bài. Ghi `nguon_url`. Người duyệt mở link để đối chiếu diễn biến. |
| `hop_thu` | ~15 (10%) | 0 | Tin rác hoặc lừa đảo mà chính các thành viên nhận được. **Che** số điện thoại, số tài khoản, CCCD, họ tên thật trước khi dán. |
| `dong_vai` | ~75 (50%) | 46 | Đợt 1 do LLM soạn nháp. Mỗi ca phải có một người sửa cho giống chat thật (teencode, viết tắt, không dấu, lỗi chính tả) rồi điền `nguoi_duyet`. |
| Không lừa đảo | ~50 (1/3) | 29 | Rải đều cả ba nguồn. Ưu tiên ca thật dễ nhầm: OTP thật, bạn vay thật, shipper thật, thông báo trường thật. |

**Đợt sau cần bù**:
- Thêm ca ở **bước 1–3**. Hiện phần lớn ca đang ở bước 4, trong khi giá trị của sản phẩm là cảnh báo *sớm* và đoán được bước tiếp theo.
- Thêm ca chat dài nhiều ngày.
- Thêm ca từ ảnh chụp màn hình (OCR).
- Thêm ca nhóm 4 và nhóm 5.

## Checklist người duyệt (mỗi ca)

1. Đọc như người thật: câu chữ có giống tin nhắn thật không? Sửa cho tự nhiên.
2. Nhãn đúng quy tắc trên chưa? Đặc biệt là `buoc` và `co_lap`.
3. Bằng chứng có phải câu then chốt không, hay chỉ là câu chung chung?
4. Không còn dữ liệu cá nhân thật.
5. Điền `nguoi_duyet`, chạy `kiem-tra.py`.
