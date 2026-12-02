"use strict";

const $ = (id) => document.getElementById(id);
const scenarios = {
  "phat-nguoi": {
    sender: "Anh Minh · Hồ sơ phương tiện",
    messages: [
      ["them", "Chào bạn, tôi liên hệ về hồ sơ phương tiện đang chờ xử lý."],
      ["me", "Tôi kiểm tra hồ sơ ở đâu được?"],
      ["them", "Bạn xem thông tin bên dưới trong hôm nay nhé."],
    ],
    domain: "tra-cuu-hoso.invalid",
    title: "Một trang tra cứu giả có thể hiện ra",
    screen: "Cổng tra cứu mẫu",
    state: "Yêu cầu bổ sung thông tin cá nhân",
    effect: "Trang có thể mượn tên cơ quan chức năng rồi hỏi thông tin cá nhân hoặc yêu cầu nộp tiền. Bản mô phỏng dừng ở đây.",
    signal: "Giai đoạn gây áp lực rồi dẫn sang link lạ. Cụm “trong hôm nay” thúc người nhận làm ngay.",
    advice: "Tự tra cứu qua ứng dụng hoặc cổng chính thức bạn đã biết.",
  },
  "giao-hang": {
    sender: "Tuấn · Hỗ trợ giao hàng",
    messages: [
      ["them", "Chào bạn, đơn hôm qua vừa bị hủy. Bên mình có ghi nhận khoản phí cần hoàn."],
      ["me", "Tôi xem trên ứng dụng mua hàng được không?"],
      ["them", "Mình có gửi trang xem trạng thái riêng ở dưới."],
    ],
    domain: "hoan-phi-don-hang.invalid",
    title: "Một trang giả có thể mời cài ứng dụng",
    screen: "Ứng dụng giao hàng mẫu",
    state: "Đã dừng trước khi tải tệp",
    effect: "Bên ngoài demo, tệp được giới thiệu là ứng dụng giao hàng có thể chứa mã độc. Ở đây bạn chỉ xem mô tả, thiết bị không tải hay cài tệp nào.",
    signal: "Giai đoạn dẫn sang link lạ. Cụm “trang xem trạng thái riêng” đưa người nhận ra khỏi ứng dụng mua hàng.",
    advice: "Mở ứng dụng mua hàng và kiểm tra trạng thái đơn từ lịch sử đặt hàng.",
  },
  "viec-nhe": {
    sender: "Thảo · Tuyển CTV",
    messages: [
      ["them", "Chào bạn, mình gửi thông tin việc cộng tác bạn hỏi hôm trước nè."],
      ["me", "Công việc tính hoa hồng thế nào vậy?"],
      ["them", "Ví nhiệm vụ có hiện một khoản. Mình gửi trang xem điều kiện rút ở dưới nhé."],
    ],
    domain: "viec-lam-ctv.invalid",
    title: "Một ví giả có thể đòi nạp tiền",
    screen: "Ví nhiệm vụ mẫu",
    state: "Yêu cầu nạp tiền để mở khóa rút tiền",
    effect: "Số dư trên màn hình chỉ là con số do người dựng trang đặt. Kẻ lừa có thể lấy cớ mở khóa rút tiền để đòi nạp thêm.",
    signal: "Giai đoạn tạo niềm tin bằng số dư rồi đòi tiền. Hãy để ý bất kỳ yêu cầu trả phí nào để lấy việc hoặc rút hoa hồng.",
    advice: "Dừng giao dịch và kiểm tra nhà tuyển dụng qua kênh chính thức của họ.",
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
    : "Một biên nhận có thể được dựng lên.";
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
