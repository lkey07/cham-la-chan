"use strict";

const $ = (id) => document.getElementById(id);
const scenarios = {
  "phat-nguoi": {
    sender: "Minh · Tra cứu phạt nguội",
    messages: [
      ["them", "Chào bạn, phương tiện đăng ký theo số điện thoại này có 1 biên bản vi phạm giao thông ghi qua camera, chưa được xử lý."],
      ["me", "Tôi kiểm tra biên bản ở đâu được?"],
      ["them", "Bạn tra cứu và nộp phạt ở đường link bên dưới trong hôm nay nhé. Quá hạn, hồ sơ sẽ chuyển sang cưỡng chế."],
    ],
    domain: "tra-cuu-hoso.invalid",
    title: "Một trang tra cứu giả sẽ hiện ra",
    screen: "Cổng tra cứu giả",
    state: "Yêu cầu nhập số CCCD, thông tin thẻ ngân hàng và mã OTP",
    effect: "Trang mượn tên cơ quan công an để lấy thông tin cá nhân và thông tin thẻ, rồi dùng mã OTP để rút tiền khỏi tài khoản. Bản mô phỏng dừng ở đây.",
    signal: "Người lạ báo bạn vi phạm, gửi kèm đường link để nộp phạt và dọa “trong hôm nay, quá hạn sẽ cưỡng chế” để bạn làm ngay, không kịp kiểm tra.",
    advice: "Không bấm link trong tin nhắn. Công an không thu tiền phạt qua đường link gửi cho bạn. Hãy tự mở trang hoặc ứng dụng chính thức để tra cứu, hoặc hỏi trực tiếp cơ quan công an.",
  },
  "giao-hang": {
    sender: "Tuấn · Hỗ trợ giao hàng",
    messages: [
      ["them", "Chào bạn, đơn hàng của bạn giao không thành công nên đã bị hủy. Bên mình sẽ hoàn lại 35.000đ phí giao hàng cho bạn."],
      ["me", "Sao tôi không thấy trong ứng dụng mua hàng?"],
      ["them", "Khoản hoàn được xử lý riêng bạn ơi. Bạn cài ứng dụng nhận hoàn phí ở link dưới, làm trong 30 phút kẻo bị hủy hoàn tiền nhé."],
    ],
    domain: "hoan-phi-don-hang.invalid",
    title: "Một trang giả sẽ mời bạn cài ứng dụng",
    screen: "Ứng dụng nhận hoàn phí giả",
    state: "Đã dừng trước khi tải tệp",
    effect: "Ngoài đời, tệp này thường là ứng dụng chứa mã độc: nó xin quyền đọc tin nhắn, lấy mã OTP và điều khiển điện thoại để chuyển tiền. Trong demo, máy bạn không tải hay cài tệp nào.",
    signal: "Kéo bạn ra khỏi ứng dụng mua hàng, bắt cài ứng dụng lạ từ đường link, và hối thúc bằng hạn “30 phút”.",
    advice: "Đơn hàng và tiền hoàn chỉ kiểm tra trong ứng dụng mua hàng bạn đã cài sẵn. Không cài ứng dụng từ đường link người lạ gửi.",
  },
  "viec-nhe": {
    sender: "Thảo · Tuyển cộng tác viên",
    messages: [
      ["them", "Chào bạn, bên mình tuyển cộng tác viên online: thả tim, theo dõi video cho shop, mỗi nhiệm vụ 20.000đ, làm trên điện thoại."],
      ["me", "Hoa hồng tính thế nào vậy?"],
      ["them", "Hoa hồng cộng vào ví nhiệm vụ, đủ 100.000đ là rút được. Bạn xem ví và điều kiện rút tiền ở link dưới nhé."],
    ],
    domain: "viec-lam-ctv.invalid",
    title: "Một ví nhiệm vụ giả sẽ đòi nạp tiền",
    screen: "Ví nhiệm vụ giả",
    state: "Yêu cầu nạp 500.000đ để mở khóa rút tiền",
    effect: "Số dư trên ví chỉ là con số do kẻ lừa tự đặt. Họ trả vài khoản nhỏ lúc đầu để bạn tin, rồi bắt nạp tiền để “mở khóa”, nạp xong lại báo lỗi và đòi nạp thêm.",
    signal: "Việc nhẹ mà lương cao, trả thưởng nhỏ trước để tạo niềm tin, rồi đòi bạn chuyển tiền mới được rút.",
    advice: "Việc làm thật không bắt bạn nộp tiền để nhận lương hay rút hoa hồng. Bị đòi nạp tiền là dừng ngay, dù ví đang hiện bao nhiêu tiền.",
  },
};

const scenarioButtons = [...document.querySelectorAll("[data-case]")];
const outcome = $("hau-qua");
const openLink = $("mo-link");

function selectScenario(button) {
  const sample = scenarios[button.dataset.case];
  for (const control of scenarioButtons) {
    control.setAttribute("aria-pressed", String(control === button));
  }
  $("avatar-mau").className = "avatar portrait " + button.dataset.case;
  $("nguoi-gui").textContent = sample.sender;
  $("tin-mau").replaceChildren(...sample.messages.map(([side, text]) => {
    const line = document.createElement("li");
    line.className = "bubble " + side;
    const speaker = document.createElement("span");
    speaker.className = "sr-only";
    speaker.textContent = (side === "me" ? "Bạn" : sample.sender) + ": ";
    line.append(speaker, text);
    return line;
  }));
  $("dia-chi-mau").textContent = sample.domain;
  $("tieu-de-hau-qua").textContent = sample.title;
  $("man-hinh-mau").textContent = sample.screen;
  $("trang-thai-mau").textContent = sample.state;
  $("noi-dung-hau-qua").textContent = sample.effect;
  $("dau-hieu").textContent = sample.signal;
  $("buoc-an-toan").textContent = sample.advice;
  outcome.hidden = true;
  openLink.setAttribute("aria-expanded", "false");
}

for (const button of scenarioButtons) {
  button.addEventListener("click", () => selectScenario(button));
}

openLink.addEventListener("click", () => {
  outcome.hidden = false;
  openLink.setAttribute("aria-expanded", "true");
  $("tieu-de-hau-qua").focus();
});

const transaction = $("giao-dich");
const closeTransaction = $("dong-giao-dich");
const screens = [...transaction.querySelectorAll("[data-screen]")];
let stageTimer;
let currentScreen = "home";

function showScreen(name, focus = true) {
  clearTimeout(stageTimer);
  currentScreen = name;
  for (const screen of screens) {
    const active = screen.dataset.screen === name;
    screen.hidden = !active;
    if (active && focus) screen.querySelector("h1").focus({ preventScroll: true });
  }
  if (focus) window.scrollTo(0, 0);
}

function reveal() {
  clearTimeout(stageTimer);
  transaction.hidden = true;
  $("phan-tich").hidden = false;
  $("bat-mi").textContent = currentScreen === "success"
    ? "Bạn vừa thấy một màn hình giả."
    : "Biên nhận chuyển tiền có thể làm giả.";
  $("bat-mi").focus({ preventScroll: true });
  window.scrollTo(0, 0);
}

function processTransfer() {
  showScreen("processing");
  stageTimer = setTimeout(() => showScreen("success"), 1650);
}

function start(replay = false) {
  if (replay && window.location.hash) {
    history.replaceState(null, "", window.location.pathname + window.location.search);
  }
  $("phan-tich").hidden = true;
  transaction.hidden = false;
  selectScenario(scenarioButtons[0]);
  showScreen("home", replay);
}

$("mo-giao-dich").addEventListener("click", () => showScreen("review"));
$("quay-lai-vi").addEventListener("click", () => showScreen("home"));
$("xac-nhan-giao-dich").addEventListener("click", processTransfer);
$("xem-giai-thich").addEventListener("click", reveal);
closeTransaction.addEventListener("click", reveal);
$("choi-lai").addEventListener("click", () => start(true));

start();
