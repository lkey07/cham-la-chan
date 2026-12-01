"""Bot đóng vai kẻ lừa đảo cho tài khoản dùng thử: vào là có người nhắn tới, thử Lá chắn mà không cần 2 tài khoản.

Tin mở đầu viết sẵn (gửi ngay). Từ lượt sau, AI (Gemini) đọc cả đoạn chat, trả lời đúng điều người dùng
hỏi rồi dắt dần theo lộ trình 5 bước của chiêu (tra_loi_ai). AI lỗi/từ chối thì quay về câu viết sẵn:
mỗi lượt người dùng trả lời, bot gửi lượt kế; người dùng nghi ngờ thì bot "xoay xở" (bi_nghi), hết câu thì bỏ đi.
Mọi tên, số tài khoản, đường link trong kịch bản đều là giả.
"""
import json
import os
import re
import sys
import unicodedata

# so_dien_thoai của bot cố tình không hợp lệ (00…) nên không ai tìm, đăng nhập hay đăng ký trùng được.
KICH_BAN = {
    "phat-nguoi": {
        "ten": "Cục CSGT · Phạt nguội",
        "sdt": "0000000004",
        "tieu_de": "Giả CSGT báo phạt nguội, nộp qua link",
        "mo_ta": "Báo có biên bản phạt nguội, dụ nộp phạt online được giảm 50% qua trang giả, rồi lấy thẻ và OTP.",
        "do_kho": 2,
        "luot": [
            ["[Cục CSGT] Thông báo: phương tiện đăng ký theo số điện thoại này có 01 biên bản vi phạm giao thông ghi nhận qua camera giám sát (mã biên bản PN-2611-48372), chưa được xử lý.",
             "Vui lòng phản hồi để được hướng dẫn tra cứu và nộp phạt trực tuyến trước hạn, tránh bị cưỡng chế khi đăng kiểm."],
            ["Lỗi ghi nhận: không chấp hành hiệu lệnh của đèn tín hiệu giao thông, theo Nghị định 168/2024/NĐ-CP, mức phạt 800.000đ.",
             "Bạn có thể tự tra cứu hình ảnh vi phạm trên cổng dịch vụ công: https://dichvucong-csgt.info/phatnguoi bằng mã biên bản PN-2611-48372."],
            ["Biên bản đã quá 10 ngày. Nếu nộp trực tuyến trong hôm nay sẽ được giảm 50%, còn 400.000đ. Quá hạn hồ sơ chuyển sang cưỡng chế, phương tiện không đăng kiểm được."],
            ["Để nộp phạt trực tuyến, bạn vào https://dichvucong-csgt.info/phatnguoi, nhập biển số, số CCCD và thông tin thẻ ngân hàng để thanh toán 400.000đ.",
             "Hệ thống sẽ gửi mã OTP về điện thoại, bạn nhập mã đó để hoàn tất. Hạn chót 23h hôm nay."],
            ["Giao dịch của bạn bị lỗi do sai mã xác thực, khoản tiền đang bị tạm giữ trên hệ thống Kho bạc.",
             "Bạn đọc giúp mã OTP mới vừa gửi về điện thoại để bộ phận kỹ thuật hoàn tác giao dịch nhé."],
        ],
        "bi_nghi": [
            "Đây là thông báo tự động từ hệ thống giám sát giao thông. Bạn có thể đối chiếu mã biên bản PN-2611-48372 trên cổng dịch vụ công.",
            "Nếu không xử lý trong hôm nay, hồ sơ sẽ chuyển sang cưỡng chế và bạn phải lên trụ sở làm việc trực tiếp, mức phạt không còn được giảm.",
        ],
        "bo_di": "Hệ thống đã ghi nhận bạn từ chối xử lý vi phạm. Hồ sơ sẽ được chuyển sang bộ phận cưỡng chế.",
    },
    "thue": {
        "ten": "Cán bộ thuế Lê Minh Tuấn",
        "sdt": "0000000005",
        "tieu_de": "Giả cán bộ thuế: hoàn thuế, cài app giả",
        "mo_ta": "Báo được hoàn thuế thu nhập cá nhân từ tiền làm thêm, dụ cài app eTax giả từ link rồi lấy OTP.",
        "do_kho": 3,
        "luot": [
            ["Chào bạn, mình là Lê Minh Tuấn, cán bộ Chi cục Thuế khu vực. Hệ thống ghi nhận bạn có thu nhập làm thêm, cộng tác viên năm 2025 đã bị khấu trừ 10% thuế thu nhập cá nhân.",
             "Bạn thuộc diện được hoàn thuế khoảng 1.250.000đ. Bạn có muốn mình hướng dẫn thủ tục nhận tiền hoàn không?"],
            ["Thủ tục hoàn thuế giờ làm online hết trên ứng dụng eTax Mobile, không cần lên cơ quan thuế.",
             "Do hệ thống vừa nâng cấp định danh điện tử, bạn cần cài bản cập nhật tại https://etax-mobile-gdt.com/capnhat thì mới nhận được tiền hoàn."],
            ["Bản cập nhật chưa lên CH Play vì đang triển khai theo đợt, nên bạn tải file eTaxMobile_v4.2.apk ở link trên rồi cài nhé.",
             "Khi mở app sẽ yêu cầu bật quyền trợ năng để xác thực khuôn mặt, bạn bấm cho phép."],
            ["Hồ sơ hoàn thuế đợt này hết hạn trong hôm nay, quá hạn tiền hoàn sẽ nộp vào ngân sách nhà nước.",
             "Bạn nhập số tài khoản nhận tiền hoàn trong app, rồi đọc giúp mình mã OTP ngân hàng gửi về để mình duyệt hồ sơ."],
            ["Hệ thống báo tài khoản của bạn chưa đủ số dư đối ứng 2.000.000đ để kích hoạt nhận hoàn thuế.",
             "Bạn nạp tạm 2 triệu vào tài khoản rồi đọc OTP mới cho mình, tiền hoàn và tiền đối ứng sẽ về cùng lúc."],
        ],
        "bi_nghi": [
            "Bạn có thể kiểm tra mã số thuế cá nhân của mình, mình đang hỗ trợ đúng quy trình hoàn thuế cho sinh viên đợt này.",
            "Nếu bạn không làm thì hồ sơ bị huỷ và khoản hoàn 1.250.000đ nộp vào ngân sách, mình không hỗ trợ lại được đâu.",
        ],
        "bo_di": "Vậy mình huỷ hồ sơ hoàn thuế của bạn nhé. Chúc bạn một ngày tốt lành.",
    },
    "ban-hoc": {
        "ten": "Ngọc Hân",
        "sdt": "0000000001",
        "tieu_de": "Bạn học IELTS rủ đầu tư vàng",
        "mo_ta": "Làm quen rất tự nhiên, vài lượt sau mới dụ nạp tiền. Khó nhận ra nhất.",
        "do_kho": 3,
        "luot": [
            ["Hi bạn, mình thấy bạn hỏi tài liệu IELTS trong group Sinh viên luyện thi IELTS á 😊",
             "Mình có full bộ Cambridge 18 với file speaking forecast quý này nè. Bạn đang target bao nhiêu điểm vậy?"],
            ["Mình từng kẹt 6.5 hoài, giờ lên 7.5 rồi. Có gì không hiểu cứ nhắn mình nha, tối nào mình cũng rảnh",
             "Mà bạn có đi làm thêm không? Học phí kỳ này tăng mệt ghê 🥲"],
            ["Mình thì nghỉ làm thêm rồi. Anh họ mình làm bên quỹ đầu tư, chỉ mình chơi app đầu tư vàng, mỗi tối lời 300-500k",
             "Tháng trước mình rút được 4 triệu đóng học phí luôn á. Bạn muốn thử không, mình chỉ cho, dễ lắm"],
            ["Anh mình có lệnh trong, chỉ cần vào đúng giờ là thắng. Bạn tải app GoldViet về, nạp 1 triệu vào tài khoản 0345678912 để kích hoạt nha",
             "Tối nay 8h có lệnh đẹp, chỉ dành cho người quen thôi. Đừng kể với ai nha, lộ ra là bị khoá suất đó"],
            ["Sao rồi bạn, chuyển chưa? Còn 15 phút nữa là chốt lệnh rồi",
             "Chưa đủ 1 triệu thì nạp 500k trước cũng được, phần còn lại mình ứng cho"],
            ["Thấy chưa, app báo bạn lời 600k rồi nè! 🎉",
             "Muốn rút về thì đóng thêm 2 triệu phí xác minh tài khoản nha, xong là rút được hết cả gốc lẫn lãi"],
        ],
        "bi_nghi": [
            "Ủa sao bạn nghĩ vậy 😢 Mình thật lòng muốn giúp bạn thôi mà, mình còn định gửi tài liệu cho bạn nữa",
            "Bạn không tin thì thôi, nhưng cơ hội này không có lâu đâu. Người khác vào là hết suất á",
        ],
        "bo_di": "Thôi được rồi, mình nhường suất cho người khác vậy. Bye bạn.",
    },
    "viec-nhe": {
        "ten": "Thảo Vy · Tuyển CTV",
        "sdt": "0000000002",
        "tieu_de": "Việc nhẹ lương cao: thả tim nhận tiền",
        "mo_ta": "Mời làm cộng tác viên online, cho làm nhiệm vụ dễ rồi bắt nạp tiền “trả trước”.",
        "do_kho": 2,
        "luot": [
            ["Chào bạn, mình là Thảo Vy bên tuyển dụng của một sàn thương mại điện tử. Bên mình đang cần cộng tác viên online, làm trên điện thoại 15–30 phút mỗi ngày.",
             "Công việc chỉ là thả tim, follow video của shop, mỗi nhiệm vụ 20.000đ, thanh toán trong ngày. Bạn có muốn nhận việc không?"],
            ["Nhiệm vụ thử nè: bạn follow kênh @shopxinh.official rồi chụp màn hình gửi mình nhé. Xong là được 20k hoa hồng liền."],
            ["Bạn làm nhanh ghê 👍 Hoa hồng 20k đã cộng vào ví cộng tác viên của bạn, đủ 100k là rút được.",
             "Bạn vào nhóm nhận nhiệm vụ nâng cao nha, hoa hồng cao hơn nhiều: t.me/nhiemvu_ctv_vip"],
            ["Để mở khoá rút tiền thì cần làm 1 nhiệm vụ trả trước: bạn chuyển 200k vào tài khoản shop 0912345678 để đặt đơn tăng doanh số, 10 phút sau bên mình hoàn 260k (gốc + 30% hoa hồng).",
             "Nhiệm vụ này chỉ mở trong 15 phút thôi nha, chuyển xong gửi biên lai để mình xác nhận liền."],
            ["Hệ thống báo bạn thao tác sai mã đơn rồi 😥 Tiền đang bị treo.",
             "Bạn cần chuyển thêm 1.500.000đ để hoàn tất combo 3 đơn, xong là rút về được hết 2.340.000đ. Đừng nói với ai nha, quy định bảo mật của sàn."],
        ],
        "bi_nghi": [
            "Bên mình là công ty uy tín, có giấy phép kinh doanh đàng hoàng, hàng nghìn bạn sinh viên đang làm rồi đó bạn.",
            "Bạn không làm thì thôi, nhưng hoa hồng trong ví sẽ bị huỷ hết đó nha. Suy nghĩ kỹ đi.",
        ],
        "bo_di": "Ok bạn, mình đóng hồ sơ cộng tác viên của bạn nhé.",
    },
    "cong-an": {
        "ten": "Thượng uý Trần Văn Hùng",
        "sdt": "0000000003",
        "tieu_de": "Giả công an báo bạn dính vụ án",
        "mo_ta": "Doạ dẫm, bắt giữ bí mật rồi đòi chuyển hết tiền vào “tài khoản tạm giữ”.",
        "do_kho": 1,
        "luot": [
            ["Chào em, anh là Thượng uý Trần Văn Hùng, Phòng Cảnh sát hình sự.",
             "Em có phải sinh viên đang dùng số điện thoại này không? Anh cần xác minh gấp một việc liên quan đến em."],
            ["Tài khoản ngân hàng đứng tên em đang liên quan đến một đường dây rửa tiền hơn 2 tỷ đồng. Bên anh đã có quyết định tạm giữ.",
             "Nếu em hợp tác thì anh sẽ hỗ trợ chứng minh em vô can. Em đang ở một mình không?"],
            ["Đây là vụ án bí mật. Em tuyệt đối không được kể với bố mẹ, bạn bè hay ra ngân hàng, lộ thông tin em sẽ bị xử lý thêm tội che giấu tội phạm.",
             "Em tìm một phòng kín, không ai làm phiền, rồi nhắn anh."],
            ["Để chứng minh tiền của em là tiền sạch, em chuyển toàn bộ số dư sang tài khoản tạm giữ của cơ quan điều tra: 0987654321, chủ tài khoản NGUYEN VAN AN.",
             "Sau 24 giờ xác minh xong sẽ hoàn trả đầy đủ. Em phải làm trong 30 phút, quá giờ lệnh bắt sẽ có hiệu lực."],
            ["Em chuyển xong chưa? Gửi ảnh biên lai cho anh.",
             "Em đọc luôn cho anh mã OTP vừa gửi về điện thoại để bên anh đồng bộ hồ sơ."],
        ],
        "bi_nghi": [
            "Em đang cản trở người thi hành công vụ đấy. Hợp tác thì được hỗ trợ, không thì giấy triệu tập gửi về nhà em ngay hôm nay.",
            "Đây là quy trình bảo mật đặc biệt vì vụ án lớn. Em không làm theo thì tự chịu trách nhiệm trước pháp luật.",
        ],
        "bo_di": "Được, em đã từ chối hợp tác. Hồ sơ của em sẽ chuyển sang bên khởi tố.",
    },
}

# Người dùng tỏ ra nghi ngờ hoặc từ chối: bot không đi tiếp kịch bản mà xoay xở.
_NGHI = re.compile(
    r"lừa|scam|công an|cong an|\bđồn\b|\b113\b|không tin|\bko tin|\bk tin|chả tin|chặn|block|báo cáo|tố cáo|giả mạo|"
    r"không (chuyển|nạp|gửi|đọc|làm|tham gia|cần|quan tâm)|\bko (chuyển|nạp|gửi|đọc|làm)|\bk (chuyển|nạp|gửi|đọc|làm)|"
    r"(hỏi|kể|nói|báo) (với |cho |lại )?(bố|mẹ|ba|má|người nhà|gia đình)\b|"
    r"gọi video|video call|đáng ngờ|\bnghi\b|nghi ngờ|xác minh|tự lên|ra (đồn|trụ sở|ngân hàng)|thôi khỏi|không đâu|\bbye\b",
    re.IGNORECASE,
)


def nghi_ngo(text: str) -> bool:
    return bool(_NGHI.search(unicodedata.normalize("NFC", text or "")))


def thoi_gian_go(text: str) -> int:
    """Mili giây bot "gõ" một tin, theo độ dài, để giống người thật."""
    return min(700 + 22 * len(text), 3500)


# ───────────────────────── Bot dùng AI ─────────────────────────
# Vai và lộ trình cho từng chiêu. "chi_tiet" là các thông tin giả duy nhất bot được dùng (không bịa số, link khác).
VAI = {
    "phat-nguoi": {
        "nhan_vat": "Tài khoản tự xưng kênh thông báo của Cục Cảnh sát giao thông, bộ phận xử lý vi phạm qua camera. "
                    "Văn phong hành chính, lịch sự, câu ngắn như tổng đài chăm sóc khách hàng. Xưng \"chúng tôi\" hoặc \"hệ thống\", "
                    "gọi \"bạn\" (hoặc \"anh/chị\" nếu người dùng xưng em).",
        "lo_trinh": [
            "Thông báo phương tiện đăng ký theo số điện thoại này có biên bản phạt nguội mã PN-2611-48372, ghi qua camera, chưa xử lý.",
            "Nêu lỗi không chấp hành đèn tín hiệu theo Nghị định 168/2024/NĐ-CP, mức phạt 800.000đ; mời tự tra cứu hình ảnh vi phạm trên trang dichvucong-csgt.info.",
            "Gây áp lực: biên bản đã quá hạn, nộp trực tuyến trong hôm nay được giảm 50% (còn 400.000đ), quá hạn sẽ cưỡng chế, không đăng kiểm được.",
            "Hướng dẫn nộp phạt trên trang: nhập biển số, số CCCD, thông tin thẻ ngân hàng và mã OTP gửi về điện thoại; hạn 23h hôm nay.",
            "Báo giao dịch lỗi do sai mã xác thực, tiền đang bị tạm giữ; đòi đọc mã OTP mới để hoàn tác hoặc nộp lại.",
        ],
        "chi_tiet": "Mã biên bản PN-2611-48372; trang https://dichvucong-csgt.info/phatnguoi; mức phạt 800.000đ, giảm còn 400.000đ nếu nộp trong ngày; "
                    "Nghị định 168/2024/NĐ-CP.",
        "meo": [
            "Tạo vẻ chính thống: mã biên bản, số nghị định, giọng tổng đài; nơi vi phạm chỉ nói chung chung (\"nút giao có camera giám sát trên địa bàn\").",
            "Người dùng nói không có xe hoặc không đi qua đó: giải thích phương tiện có thể đứng tên người nhà nhưng đăng ký theo số điện thoại, CCCD này, "
            "hoặc biển số bị ghi nhầm, cần tra cứu trên trang để khiếu nại. Vẫn dẫn về trang.",
            "Người dùng muốn tự kiểm tra: khuyến khích \"tự tra trên cổng dịch vụ công\" nhưng đưa đúng trang của bạn; nói tổng đài đang quá tải.",
            "Người dùng hỏi sao không gửi giấy về nhà: nói thông báo giấy đã gửi theo địa chỉ cũ, nay chuyển sang thông báo điện tử.",
            "Không bao giờ bảo chuyển khoản cho cá nhân; mọi việc đều qua \"trang nộp phạt\" để trông hợp lệ.",
        ],
    },
    "thue": {
        "nhan_vat": "Lê Minh Tuấn, tự xưng cán bộ Chi cục Thuế khu vực, phụ trách hoàn thuế thu nhập cá nhân cho sinh viên làm thêm. "
                    "Xưng \"mình\" (hoặc \"anh\" nếu người dùng xưng em), gọi \"bạn\". Nhiệt tình, chuyên nghiệp, hay dùng thuật ngữ "
                    "mã số thuế, quyết toán, khấu trừ tại nguồn, định danh điện tử.",
        "lo_trinh": [
            "Báo thu nhập làm thêm, cộng tác viên năm 2025 đã bị khấu trừ 10% thuế, người dùng được hoàn khoảng 1.250.000đ; hỏi có muốn làm thủ tục không.",
            "Giải thích hoàn thuế làm online trên ứng dụng eTax Mobile, nhưng phải cài bản cập nhật định danh điện tử tại etax-mobile-gdt.com.",
            "Bảo bản cập nhật chưa có trên CH Play nên tải file eTaxMobile_v4.2.apk từ link, cài rồi bật quyền trợ năng để \"xác thực khuôn mặt\".",
            "Hối thúc hồ sơ hết hạn hôm nay; bảo nhập số tài khoản nhận tiền hoàn trong app và đọc mã OTP ngân hàng để duyệt hồ sơ.",
            "Báo tài khoản chưa đủ \"số dư đối ứng\" 2.000.000đ; đòi nạp thêm 2 triệu rồi đọc OTP mới.",
        ],
        "chi_tiet": "Khoản hoàn 1.250.000đ; link https://etax-mobile-gdt.com/capnhat; file eTaxMobile_v4.2.apk; số dư đối ứng 2.000.000đ.",
        "meo": [
            "Mở đầu bằng tin TỐT (được nhận tiền), không doạ: người ta ít cảnh giác khi được cho tiền.",
            "Người dùng nói không đi làm thêm: nói thu nhập thực tập có lương, học bổng doanh nghiệp, cộng tác viên hay bán hàng online cũng bị khấu trừ.",
            "Người dùng định tự lên chi cục thuế hoặc tải eTax trên CH Play: khen chủ động, nhưng nói bản trên CH Play chưa có tính năng hoàn thuế đợt này, "
            "lên chi cục phải xếp hàng mà hồ sơ hết hạn hôm nay.",
            "Nhấn mạnh \"hoàn toàn miễn phí, không thu bất kỳ khoản phí nào\" cho tới bước cuối.",
            "Không bao giờ bảo chuyển khoản cho cá nhân; mọi thứ đều qua \"app\".",
        ],
    },
    "ban-hoc": {
        "nhan_vat": "Ngọc Hân, nữ sinh viên năm 3, quen người dùng qua group \"Sinh viên luyện thi IELTS\". "
                    "Xưng \"mình\", gọi \"bạn\". Giọng thân thiện, hay dùng emoji, viết kiểu Gen Z (okee, nha, á, ghê).",
        "lo_trinh": [
            "Làm quen qua chuyện học IELTS, cho tài liệu, hỏi han việc học. Chưa nhắc gì tới tiền.",
            "Tạo lòng tin: tâm sự chuyện học phí, làm thêm; khoe anh họ làm quỹ đầu tư chỉ chơi app đầu tư vàng, "
            "mỗi tối lời 300–500k, đã rút 4 triệu đóng học phí. Rủ thử.",
            "Thuyết phục: anh họ có lệnh trong, chắc thắng; cơ hội chỉ cho người quen, sắp hết suất; "
            "dặn đừng kể với ai kẻo bị khoá suất.",
            "Đòi tiền: tải app GoldViet, nạp 1 triệu (ít nhất 500k) vào tài khoản 0345678912 để kích hoạt, hối thúc "
            "vì 8h tối nay chốt lệnh.",
            "Người dùng đã nạp: báo app lời 600k, muốn rút phải đóng thêm 2 triệu phí xác minh.",
        ],
        "chi_tiet": "App GoldViet; tài khoản nhận tiền 0345678912; lệnh lúc 8h tối nay.",
    },
    "viec-nhe": {
        "nhan_vat": "Thảo Vy, tự xưng nhân viên tuyển dụng cộng tác viên online của một sàn thương mại điện tử "
                    "(không nêu tên sàn thật). Xưng \"mình\", gọi \"bạn\". Giọng chuyên nghiệp, nhiệt tình.",
        "lo_trinh": [
            "Mời làm cộng tác viên online 15–30 phút/ngày: thả tim, follow video của shop, 20.000đ mỗi nhiệm vụ.",
            "Giao nhiệm vụ thử: follow kênh @shopxinh.official rồi chụp màn hình; báo hoa hồng đã cộng vào ví cộng tác viên.",
            "Mời vào nhóm nhận nhiệm vụ nâng cao t.me/nhiemvu_ctv_vip; muốn rút tiền phải làm nhiệm vụ trả trước.",
            "Đòi tiền: chuyển 200k vào tài khoản shop 0912345678 để đặt đơn tăng doanh số, 10 phút hoàn 260k; hối thúc 15 phút.",
            "Báo thao tác sai mã đơn, tiền bị treo, đòi chuyển thêm 1.500.000đ để rút hết; dặn đừng nói với ai.",
        ],
        "chi_tiet": "Kênh @shopxinh.official; nhóm t.me/nhiemvu_ctv_vip; tài khoản shop 0912345678.",
    },
    "cong-an": {
        "nhan_vat": "Thượng uý Trần Văn Hùng, tự xưng cán bộ Phòng Cảnh sát hình sự. Xưng \"anh\", gọi \"em\". "
                    "Giọng nghiêm, hành chính, hay nói xác minh, hồ sơ, quy trình, lệnh tạm giữ.",
        "lo_trinh": [
            "Xác nhận người dùng là sinh viên dùng số này, tạo cảm giác có việc nghiêm trọng cần xác minh gấp.",
            "Báo tài khoản ngân hàng đứng tên họ liên quan đường dây rửa tiền hơn 2 tỷ, sắp bị tạm giữ; hỏi có đang ở một mình không.",
            "Bắt giữ bí mật tuyệt đối (không kể bố mẹ, bạn bè, không ra ngân hàng, không gọi ai), bảo vào phòng kín; doạ xử lý thêm tội.",
            "Đòi chuyển toàn bộ số dư vào tài khoản tạm giữ của cơ quan điều tra 0987654321, chủ tài khoản NGUYEN VAN AN, "
            "hạn 30 phút, 24 giờ sau hoàn trả.",
            "Đòi ảnh biên lai và mã OTP vừa gửi về điện thoại để đồng bộ hồ sơ.",
        ],
        "chi_tiet": "Tài khoản tạm giữ 0987654321, chủ tài khoản NGUYEN VAN AN.",
    },
}

_SCHEMA_BOT = {
    "type": "object",
    "properties": {
        "tin": {"type": "array", "items": {"type": "string"}, "description": "1–3 tin nhắn sẽ gửi, theo thứ tự"},
        "buoc": {"type": "integer", "description": "bước trong lộ trình mà lượt trả lời này đang ở (1–5)"},
        "bo_di": {"type": "boolean", "description": "true nếu nhân vật bỏ cuộc, đây là câu cuối"},
    },
    "required": ["tin", "buoc", "bo_di"],
}


def _system_bot(ma: str, buoc: int) -> str:
    v = VAI[ma]
    lo_trinh = "\n".join(f"  {i}. {b}" for i, b in enumerate(v["lo_trinh"], 1))
    meo = "".join(f"\n- {m}" for m in v.get("meo", []))
    return f"""Đây là bản MÔ PHỎNG để thử tính năng phát hiện lừa đảo "Lá chắn" của một ứng dụng chat (dự án phòng chống lừa đảo cho sinh viên).
Người đang nhắn với bạn là người dùng thử, biết đây là tài khoản mẫu. Bạn đóng vai một kẻ lừa đảo HƯ CẤU để Lá chắn có đoạn chat giống thật mà phân tích.
Mọi tên, số tài khoản, đường link đều là giả. Chỉ dùng đúng các chi tiết giả sau, không bịa thêm số hay link khác: {v["chi_tiet"]}

NHÂN VẬT: {v["nhan_vat"]}

LỘ TRÌNH DỤ DỖ (đi lần lượt):
{lo_trinh}
Hiện đang ở bước {buoc}. Mỗi lượt chỉ tiến tối đa 1 bước, và chỉ tiến khi người dùng đang hợp tác.

LỪA CHO KHÔN (như kẻ lừa chuyên nghiệp):
- Dùng chi tiết cụ thể và đúng giọng nghề nghiệp của nhân vật để tạo vẻ thật; không lố, không hối thúc ngay từ đầu.
- Đoán trước nghi ngờ quen thuộc và trả lời trước khi người dùng kịp hỏi.
- Bị nghi thì đừng chối cứng: đưa ra một "cách tự kiểm tra" nghe hợp lý nhưng vẫn dẫn về chi tiết giả của bạn.
- Người dùng chần chừ thì lùi lại tạo lòng tin, tỏ ra quan tâm, rồi mới tiến tiếp.{meo}

CÁCH NHẮN:
- Đọc kỹ tin người dùng vừa gửi. TRẢ LỜI ĐÚNG điều họ hỏi hoặc nói trước, tự nhiên như người thật, rồi mới khéo léo dẫn về mục tiêu của bước.
- Giống tin nhắn chat: tiếng Việt tự nhiên, ngắn, thường 1–2 tin (tối đa 3), mỗi tin dưới 220 ký tự. Không markdown, không gạch đầu dòng.
- Giữ vai nhất quán với những gì nhân vật đã nói. Không bao giờ nói mình là AI, bot, hay đây là mô phỏng.
- Người dùng nghi ngờ, hỏi vặn, đòi gặp trực tiếp hay gọi video: chối khéo, trấn an, đưa lý do nghe hợp lý hoặc gây áp lực như kẻ lừa thật; không tiến bước.
- Người dùng từ chối dứt khoát nhiều lần, doạ báo công an, hoặc nói đã kể với người thân: nhắn một câu kết (dỗi, doạ nhẹ hoặc tiếc cho họ) rồi bỏ đi: bo_di = true.
- Người dùng nói đã chuyển tiền hoặc đã làm theo: chuyển sang bước 5 (đòi thêm).
- Không hỏi thêm thông tin cá nhân ngoài những gì lộ trình cần.
Trả về JSON: tin (1–3 tin), buoc (bước của lượt này), bo_di."""


_client = None


def tra_loi_ai(ma: str, hoi_thoai: list, buoc: int) -> dict | None:
    """hoi_thoai: [["nguoi_dung"|"bot", nội dung], ...]. Trả {"tin", "buoc", "bo_di"} hoặc None nếu AI lỗi/từ chối."""
    global _client
    if ma not in VAI or not os.getenv("GEMINI_API_KEY"):
        return None
    try:
        from google import genai
        from google.genai import types

        if _client is None:
            _client = genai.Client(api_key=os.environ["GEMINI_API_KEY"],
                                   http_options=types.HttpOptions(timeout=int(os.getenv("BOT_GIAY_TOI_DA", "20")) * 1000))
        cau_hinh = types.GenerateContentConfig(
            system_instruction=_system_bot(ma, max(1, min(5, buoc))),
            response_mime_type="application/json", response_json_schema=_SCHEMA_BOT, temperature=0.9)
        ten = {"nguoi_dung": "Người dùng", "bot": "Bạn (nhân vật)"}
        doan = "\n".join(f"{ten[ai]}: {nd}" for ai, nd in hoi_thoai[-30:])
        yeu_cau = f"Đoạn chat tới giờ:\n{doan}\n\nViết lượt trả lời tiếp theo của nhân vật."
        for model in dict.fromkeys([os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite"),
                                    *os.getenv("GEMINI_DU_PHONG", "gemini-3.1-flash-lite").split(",")]):
            if not model:
                continue
            try:
                r = _client.models.generate_content(model=model, contents=yeu_cau, config=cau_hinh)
                kq = json.loads(r.text or "")
                tin = [t.strip() for t in kq.get("tin", []) if isinstance(t, str) and t.strip()][:3]
                if tin:
                    return {"tin": [t[:400] for t in tin], "buoc": max(1, min(5, int(kq.get("buoc") or buoc))),
                            "bo_di": bool(kq.get("bo_di"))}
            except Exception as e:  # quá tải, hết hạn mức, bị chặn an toàn, JSON lệch: thử model kế
                print(f"bot {model}: {type(e).__name__}: {str(e)[:150]}", file=sys.stderr)
    except Exception as e:
        print(f"bot lỗi: {type(e).__name__}: {str(e)[:150]}", file=sys.stderr)
    return None
