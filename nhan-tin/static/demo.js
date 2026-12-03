"use strict";

const $ = (id) => document.getElementById(id);

/* Mỗi tình huống: tin nhắn (kèm cụm đáng ngờ để tô khi bật Lá chắn), cảnh báo giống trong Chạm, và hậu quả nếu mở link. */
const scenarios = {
  "phat-nguoi": {
    sender: "Dũng · Tra cứu phạt nguội",
    messages: [
      ["them", "Chào bạn, phương tiện đăng ký theo số điện thoại này có 1 biên bản vi phạm giao thông ghi qua camera, chưa được xử lý.", ["có 1 biên bản vi phạm giao thông"]],
      ["me", "Tôi kiểm tra biên bản ở đâu được?"],
      ["them", "Bạn tra cứu và nộp phạt ở đường link bên dưới trong hôm nay nhé. Quá hạn, hồ sơ sẽ chuyển sang cưỡng chế.", ["nộp phạt ở đường link bên dưới", "trong hôm nay", "chuyển sang cưỡng chế"]],
    ],
    alert: {
      level: "nguy_hiem",
      card: "Tin nhắn nộp phạt nguội giao thông",
      step: 4,
      reason: "Người lạ báo bạn vi phạm, gửi link để nộp phạt và dọa cưỡng chế để bạn làm ngay, không kịp kiểm tra.",
      next: "trang giả sẽ hỏi số CCCD, số thẻ và mã OTP.",
      reply: "Tôi sẽ tự tra cứu trên Cổng Dịch vụ công, không bấm link lạ.",
    },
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
      ["them", "Chào bạn, đơn hàng của bạn giao không thành công nên đã bị hủy. Bên mình sẽ hoàn lại 35.000đ phí giao hàng cho bạn.", ["hoàn lại 35.000đ"]],
      ["me", "Sao tôi không thấy trong ứng dụng mua hàng?"],
      ["them", "Khoản hoàn được xử lý riêng bạn ơi. Bạn cài ứng dụng nhận hoàn phí ở link dưới, làm trong 30 phút kẻo bị hủy hoàn tiền nhé.", ["xử lý riêng", "cài ứng dụng nhận hoàn phí ở link dưới", "trong 30 phút"]],
    ],
    alert: {
      level: "nguy_hiem",
      card: "Giả shipper, hãng vận chuyển",
      step: 4,
      reason: "Tiền hoàn bị kéo ra ngoài ứng dụng mua hàng, bạn bị bắt cài ứng dụng lạ từ đường link và bị hối thúc trong 30 phút.",
      next: "ứng dụng giả sẽ xin quyền đọc tin nhắn để lấy mã OTP.",
      reply: "Mình chỉ nhận hoàn tiền trong ứng dụng mua hàng, không cài app ngoài.",
    },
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
      ["them", "Chào bạn, bên mình tuyển cộng tác viên online: thả tim, theo dõi video cho shop, mỗi nhiệm vụ 20.000đ, làm trên điện thoại.", ["thả tim, theo dõi video", "mỗi nhiệm vụ 20.000đ"]],
      ["me", "Hoa hồng tính thế nào vậy?"],
      ["them", "Hoa hồng cộng vào ví nhiệm vụ, đủ 100.000đ là rút được. Bạn xem ví và điều kiện rút tiền ở link dưới nhé.", ["ví nhiệm vụ", "điều kiện rút tiền"]],
    ],
    alert: {
      level: "can_than",
      card: "Việc nhẹ lương cao, làm nhiệm vụ, chốt đơn ảo",
      step: 2,
      reason: "Việc chỉ cần thả tim mà trả 20.000đ mỗi lần, và tiền lại nằm trong một “ví nhiệm vụ” riêng có điều kiện rút.",
      next: "trả vài khoản nhỏ cho bạn tin, rồi bắt nạp tiền để “mở khoá” rút hoa hồng.",
      reply: "Việc làm thật không cần ví riêng. Mình không tham gia, cảm ơn bạn.",
    },
    domain: "viec-lam-ctv.invalid",
    title: "Một ví nhiệm vụ giả sẽ đòi nạp tiền",
    screen: "Ví nhiệm vụ giả",
    state: "Yêu cầu nạp 500.000đ để mở khóa rút tiền",
    effect: "Số dư trên ví chỉ là con số do kẻ lừa tự đặt. Họ trả vài khoản nhỏ lúc đầu để bạn tin, rồi bắt nạp tiền để “mở khóa”, nạp xong lại báo lỗi và đòi nạp thêm.",
    signal: "Việc nhẹ mà lương cao, trả thưởng nhỏ trước để tạo niềm tin, rồi đòi bạn chuyển tiền mới được rút.",
    advice: "Việc làm thật không bắt bạn nộp tiền để nhận lương hay rút hoa hồng. Bị đòi nạp tiền là dừng ngay, dù ví đang hiện bao nhiêu tiền.",
  },
};

scenarios["ban-lop"] = {
  sender: "Ngọc Ánh · Lớp trưởng K21",
  initials: "NA",
  friend: true,
  messages: [
    ["them", "Thông báo cả lớp: quỹ lớp học kỳ này là 100.000đ/bạn, để in tài liệu ôn thi và liên hoan cuối kỳ nha. Hạn đến hết thứ Sáu tuần sau."],
    ["me", "Mình chuyển vào đâu vậy Ánh?"],
    ["them", "Vẫn tài khoản quỹ lớp như đầu năm, có ghim trong nhóm lớp á. Hoặc đưa tiền mặt cho mình ở lớp cũng được. Ai nộp rồi mình cập nhật vào file chung."],
  ],
  alert: {
    level: "an_toan",
    reason: "Có nhắc tới tiền, nhưng là bạn trong danh sách bạn bè, số tiền nhỏ và có mục đích rõ, hạn thoải mái, dùng tài khoản cả lớp đã biết từ trước, nộp trực tiếp cũng được, không gửi link lạ.",
    next: "nếu tài khoản nhận tiền bỗng đổi khác hoặc bị hối thúc chuyển gấp, hãy hỏi lại trực tiếp lớp trưởng trước khi chuyển.",
  },
};

const STEP_TEXT = [
  "Họ đang làm quen, tiếp cận bạn",
  "Họ đang tạo lòng tin với bạn",
  "Họ đang gây áp lực, hối thúc hoặc bắt bạn giữ bí mật",
  "Họ đang đòi tiền, mã OTP, bấm link hoặc cài app",
  "Bạn đã làm theo yêu cầu của họ. Họ sẽ còn đòi thêm",
];
const LEVEL = {
  nguy_hiem: { title: "Cuộc trò chuyện này có dấu hiệu lừa đảo", short: "Nguy hiểm" },
  can_than: { title: "Có điểm cần để ý trong cuộc trò chuyện này", short: "Cần để ý" },
  an_toan: { title: "Chưa thấy dấu hiệu lừa đảo", short: "An toàn" },
};
const daQuet = new Set();

const el = (tag, cls, text) => {
  const n = document.createElement(tag);
  if (cls) n.className = cls;
  if (text != null) n.textContent = text;
  return n;
};
const svgShield = () => {
  const ns = "http://www.w3.org/2000/svg";
  const s = document.createElementNS(ns, "svg");
  s.setAttribute("viewBox", "0 0 24 24"); s.setAttribute("aria-hidden", "true");
  const p = document.createElementNS(ns, "path");
  p.setAttribute("d", "M12 2 4 5v6c0 5 3.4 9.4 8 11 4.6-1.6 8-6 8-11V5l-8-3Z");
  p.setAttribute("fill", "currentColor");
  const m = document.createElementNS(ns, "path");
  m.setAttribute("d", "M12 7.5v5M12 15.6h.01");
  m.setAttribute("stroke", "#fff"); m.setAttribute("stroke-width", "2.4"); m.setAttribute("stroke-linecap", "round");
  s.append(p, m);
  return s;
};

/* Chèn <mark> quanh các cụm đáng ngờ, chỉ dùng textContent nên không có HTML lạ. */
function withMarks(text, phrases) {
  const out = [];
  let rest = text;
  while (rest) {
    let best = -1, hit = "";
    for (const p of phrases) {
      const i = rest.indexOf(p);
      if (i >= 0 && (best < 0 || i < best)) { best = i; hit = p; }
    }
    if (best < 0) { out.push(document.createTextNode(rest)); break; }
    if (best > 0) out.push(document.createTextNode(rest.slice(0, best)));
    out.push(el("mark", null, hit));
    rest = rest.slice(best + hit.length);
  }
  return out;
}

const scenarioButtons = [...document.querySelectorAll("[data-case]")];
const outcome = $("hau-qua");
const openLink = $("mo-link");
const shieldSwitch = $("bat-la-chan");
let currentCase = scenarioButtons[0].dataset.case;
let shieldOn = false;

function renderMessages() {
  const sample = scenarios[currentCase];
  $("tin-mau").replaceChildren(...sample.messages.map(([side, text, marks]) => {
    const line = el("li", "bubble " + side + (shieldOn ? " " + sample.alert.level : ""));
    const speaker = el("span", "sr-only", (side === "me" ? "Bạn" : sample.sender) + ": ");
    line.append(speaker, ...(shieldOn && marks ? withMarks(text, marks) : [document.createTextNode(text)]));
    return line;
  }));
}

function renderAlert() {
  const box = $("canh-bao-mau");
  const reply = $("tra-loi-mau");
  const sample = scenarios[currentCase];
  const a = sample.alert;
  $("goi-y-bat").hidden = shieldOn;
  shieldSwitch.setAttribute("aria-checked", String(shieldOn));
  if (shieldOn) daQuet.add(currentCase);
  for (const b of scenarioButtons) {
    const tag = b.querySelector("[data-level]");
    const lv = scenarios[b.dataset.case].alert.level;
    const hien = daQuet.has(b.dataset.case);
    tag.className = "scenario-level" + (hien ? " " + lv : "");
    tag.textContent = hien ? LEVEL[lv].short : "";
  }
  if (!shieldOn) { box.hidden = true; reply.hidden = true; return; }

  if (a.level === "an_toan") {
    box.className = "alert an_toan";
    const ok = svgShield(); ok.lastChild.setAttribute("d", "m8.5 12 2.4 2.4L15.5 10");
    const tt = el("p", "alert-next"); tt.append(el("b", null, "Thói quen an toàn: "), document.createTextNode(a.next));
    const vt = el("p", "alert-private", "Lá chắn vẫn theo dõi các tin mới và chỉ lên tiếng khi có điều đáng ngờ.");
    box.replaceChildren(ok, el("strong", null, LEVEL.an_toan.title), el("p", null, a.reason), tt, vt);
    box.hidden = false; reply.hidden = true;
    return;
  }

  box.className = "alert " + a.level;
  const bars = el("span", "bars");
  for (let i = 1; i <= 5; i++) bars.append(el("i", i < a.step ? "qua" : i === a.step ? "dang" : null));
  const step = el("p", "alert-step");
  step.append(el("b", null, STEP_TEXT[a.step - 1]), document.createTextNode(` (giai đoạn ${a.step}/5)`));
  const next = el("p", "alert-next");
  next.append(el("b", null, "Họ có thể làm tiếp: "), document.createTextNode(a.next));
  box.replaceChildren(
    svgShield(),
    el("strong", null, LEVEL[a.level].title),
    el("p", "alert-card", `Giống chiêu “${a.card}”`),
    bars, step,
    el("p", null, a.reason),
    next,
    el("p", "alert-private", "Chỉ bạn thấy cảnh báo này. Người kia không biết bạn bật Lá chắn."),
  );
  box.hidden = false;

  const label = el("small", null, "Gợi ý trả lời");
  const chip = el("button", null, a.reply);
  chip.type = "button";
  chip.addEventListener("click", () => {
    const sent = el("li", "bubble me sent", a.reply);
    $("tin-mau").append(sent);
    reply.hidden = true;
  });
  reply.replaceChildren(label, chip);
  reply.hidden = false;
}

function selectScenario(button) {
  currentCase = button.dataset.case;
  const sample = scenarios[currentCase];
  for (const control of scenarioButtons) {
    control.setAttribute("aria-pressed", String(control === button));
  }
  const av = $("avatar-mau");
  av.className = sample.initials ? "avatar chu" : "avatar portrait " + currentCase;
  av.textContent = sample.initials || "";
  document.querySelector(".message-card:not(.replay-card) .stranger").hidden = !!sample.friend;
  document.querySelector(".message-card:not(.replay-card) .message-action").hidden = !sample.domain;
  $("nguoi-gui").textContent = sample.sender;
  $("dia-chi-mau").textContent = sample.domain || "";
  $("tieu-de-hau-qua").textContent = sample.title;
  $("man-hinh-mau").textContent = sample.screen;
  $("trang-thai-mau").textContent = sample.state;
  $("noi-dung-hau-qua").textContent = sample.effect;
  $("dau-hieu").textContent = sample.signal;
  $("buoc-an-toan").textContent = sample.advice;
  outcome.hidden = true;
  openLink.setAttribute("aria-expanded", "false");
  clearTimeout(scanTimer); $("quet-1").hidden = true;
  if (shieldOn) {
    const on = shieldOn; shieldOn = false; renderMessages(); renderAlert(); shieldOn = on;
    shieldSwitch.setAttribute("aria-checked", "true"); $("goi-y-bat").hidden = true;
    scanTimer = quet("quet-1", () => { renderMessages(); renderAlert(); }, 900);
  } else { renderMessages(); renderAlert(); }
}

for (const button of scenarioButtons) {
  button.addEventListener("click", () => selectScenario(button));
}

let scanTimer;
function quet(id, xong, ms = 1500) {
  const q = $(id);
  q.hidden = false; q.classList.remove("vao"); void q.offsetWidth; q.classList.add("vao");
  return setTimeout(() => { q.hidden = true; xong(); }, ms);
}
shieldSwitch.addEventListener("click", () => {
  clearTimeout(scanTimer);
  shieldOn = !shieldOn;
  shieldSwitch.setAttribute("aria-checked", String(shieldOn));
  $("goi-y-bat").hidden = shieldOn;
  if (!shieldOn) { daQuet.clear(); $("quet-1").hidden = true; renderMessages(); renderAlert(); return; }
  $("canh-bao-mau").hidden = true; $("tra-loi-mau").hidden = true;
  scanTimer = quet("quet-1", () => { renderMessages(); renderAlert(); });
});

/* "Nếu có Lá chắn": cùng đoạn chat, bật để xem (kết quả dựng sẵn) */
const sw2 = $("bat-la-chan-2");
let scan2;
sw2.addEventListener("click", () => {
  clearTimeout(scan2);
  const bat = sw2.getAttribute("aria-checked") !== "true";
  sw2.setAttribute("aria-checked", String(bat));
  $("goi-y-bat-2").hidden = bat;
  $("canh-bao-2").hidden = true; $("tra-loi-2").hidden = true; $("quet-2").hidden = true;
  $("tin-2").classList.remove("marked");
  if (bat) scan2 = quet("quet-2", () => {
    $("canh-bao-2").hidden = false; $("tra-loi-2").hidden = false; $("tin-2").classList.add("marked");
  }, 1800);
});

openLink.addEventListener("click", () => {
  outcome.hidden = false;
  openLink.setAttribute("aria-expanded", "true");
  $("tieu-de-hau-qua").focus();
});

const transaction = $("giao-dich");
const screens = [...transaction.querySelectorAll("[data-screen]")];
const SO_DU = 12450000;
const tien = (n) => n.toLocaleString("vi-VN").replace(/,/g, ".") + "đ";
const hai = (n) => String(n).padStart(2, "0");
let stageTimers = [];
let currentScreen = "home";
let soTien = 0;

function clearTimers() { stageTimers.forEach(clearTimeout); stageTimers = []; }
function later(fn, ms) { stageTimers.push(setTimeout(fn, ms)); }

function showScreen(name, focus = true) {
  clearTimers();
  currentScreen = name;
  document.querySelector(".device").dataset.app = name === "chat" ? "chat" : "wallet";
  for (const screen of screens) {
    const active = screen.dataset.screen === name;
    screen.hidden = !active;
    if (active) {
      screen.classList.remove("vao"); void screen.offsetWidth; screen.classList.add("vao");
      if (focus) screen.querySelector("h2").focus({ preventScroll: true });
    }
  }
}

/* đồng hồ và lời chào theo giờ thật của máy */
function capNhatGio() {
  const d = new Date();
  $("gio-may").textContent = `${d.getHours()}:${hai(d.getMinutes())}`;
  const h = d.getHours();
  $("loi-chao").textContent = h < 11 ? "Chào buổi sáng," : h < 14 ? "Chào buổi trưa," : h < 18 ? "Chào buổi chiều," : "Chào buổi tối,";
}

/* số tiền, lời nhắn */
function datTien(n) {
  soTien = Math.min(n, 999999999);
  $("so-tien").value = soTien ? soTien.toLocaleString("vi-VN").replace(/,/g, ".") : "";
  const vuot = soTien > SO_DU;
  $("goi-y-tien").textContent = vuot ? "Số dư không đủ để thực hiện giao dịch" : "Số dư khả dụng: " + tien(SO_DU);
  $("goi-y-tien").classList.toggle("loi", vuot);
  $("tiep-tuc").disabled = soTien < 10000 || vuot;
  for (const q of document.querySelectorAll("[data-tien]")) q.classList.toggle("on", Number(q.dataset.tien) === soTien);
}
$("so-tien").addEventListener("input", (e) => datTien(Number(e.target.value.replace(/\D/g, "")) || 0));
for (const q of document.querySelectorAll("[data-tien]")) q.addEventListener("click", () => datTien(Number(q.dataset.tien)));

function dienThongTin() {
  const nhan = $("loi-nhan").value.trim() || "Chuyển tiền";
  for (const x of document.querySelectorAll(".js-tien")) x.textContent = tien(soTien);
  for (const x of document.querySelectorAll(".js-nhan")) x.textContent = nhan;
}

/* đoạn chat: tin tới lần lượt, có "đang soạn tin" */
function playChat() {
  const bn = new Date(Date.now() - 4 * 60000);
  $("bn-gio").textContent = `${hai(bn.getHours())}:${hai(bn.getMinutes())} · Hôm nay`;
  $("bn-ma").textContent = "NEP" + String(bn.getFullYear()).slice(2) + hai(bn.getMonth() + 1) + hai(bn.getDate()) + "9107";
  const tin = [...document.querySelectorAll("#c-msgs > li:not(.c-day):not(.c-typing)")];
  const go = document.querySelector("#c-msgs .c-typing");
  tin.forEach((li) => li.hidden = true);
  $("c-actions").hidden = true;
  let t = 300;
  tin.forEach((li, k) => {
    later(() => { go.hidden = false; go.parentNode.append(go); keoXuong(); }, t);
    t += k === 2 ? 1100 : 900 + Math.min(li.textContent.length * 8, 700);
    later(() => { go.hidden = true; li.hidden = false; li.classList.add("moi"); keoXuong(); }, t);
    t += 350;
  });
  later(() => { $("c-actions").hidden = false; keoXuong(); }, t + 300);
}
function keoXuong() { const m = $("c-msgs"); m.scrollTop = m.scrollHeight; }

/* ẩn/hiện số dư */
$("an-so-du").addEventListener("click", (e) => {
  const an = e.currentTarget.getAttribute("aria-pressed") !== "true";
  e.currentTarget.setAttribute("aria-pressed", String(an));
  e.currentTarget.setAttribute("aria-label", an ? "Hiện số dư" : "Ẩn số dư");
  $("so-du").textContent = an ? "••••••••" : tien(SO_DU);
});

/* vân tay → xử lý → thành công */
function xacThuc() {
  const nut = $("van-tay");
  if (nut.classList.contains("quet")) return;
  nut.classList.add("quet");
  $("vt-trang-thai").textContent = "Đang xác thực…";
  later(() => { nut.classList.add("xong"); $("vt-trang-thai").textContent = "Xác thực thành công"; }, 900);
  later(processTransfer, 1500);
}

function processTransfer() {
  showScreen("processing");
  const buoc = [...document.querySelectorAll(".proc-steps li")];
  buoc.forEach((li) => li.className = "");
  buoc[0].className = "dang";
  later(() => { buoc[0].className = "xong"; buoc[1].className = "dang"; }, 800);
  later(() => { buoc[1].className = "xong"; buoc[2].className = "dang"; }, 1600);
  later(() => { buoc[2].className = "xong"; }, 2300);
  later(() => {
    const d = new Date();
    $("thoi-gian-gd").textContent = `${hai(d.getHours())}:${hai(d.getMinutes())} · ${hai(d.getDate())}/${hai(d.getMonth() + 1)}/${d.getFullYear()}`;
    $("ma-gd").textContent = "NEP" + String(d.getFullYear()).slice(2) + hai(d.getMonth() + 1) + hai(d.getDate()) + String(Math.floor(1000 + Math.random() * 9000));
    showScreen("success");
    later(() => { $("toast").hidden = false; }, 1400);
    later(() => { $("toast").hidden = true; }, 5400);
  }, 2700);
}

let tuChoi = false;
function reveal() {
  clearTimers();
  $("toast").hidden = true;
  transaction.hidden = true;
  $("phan-tich").hidden = false;
  const kq = $("ket-qua"), khoi = document.querySelector(".reveal");
  khoi.classList.remove("mat", "giu"); kq.hidden = true;
  if (tuChoi) {
    khoi.classList.add("giu"); kq.hidden = false;
    $("ket-qua-so").textContent = "✓ Bạn đã giữ được 5.000.000đ";
    $("ket-qua-phu").textContent = "Số dư Ví Nếp vẫn là " + tien(SO_DU);
    $("bat-mi").textContent = "Chuẩn rồi, đó là lừa đảo.";
    $("bat-mi-mo-ta").textContent = "Mỹ Linh chưa từng chuyển đồng nào cho bạn. Tấm ảnh “Chuyển tiền thành công” trong tin nhắn là ảnh dựng, ai cũng làm được trong vài phút. Bạn đã không mắc bẫy, nhưng rất nhiều người vẫn chuyển trả vì ảnh trông quá thật, lời nhắn thì đáng thương và bị hối thúc từng phút.";
  } else if (currentScreen === "success") {
    khoi.classList.add("mat"); kq.hidden = false;
    $("ket-qua-so").textContent = "−" + tien(soTien);
    $("ket-qua-phu").textContent = "Số dư Ví Nếp còn " + tien(SO_DU - soTien);
    $("bat-mi").textContent = `Bạn vừa chuyển ${tien(soTien)} cho kẻ lừa.`;
    $("bat-mi-mo-ta").textContent = "Mỹ Linh chưa từng chuyển đồng nào cho bạn. Tấm ảnh “Chuyển tiền thành công” trong tin nhắn là ảnh dựng, ai cũng làm được trong vài phút. Lúc bạn mở ví, số dư vẫn là 12.450.000đ và lịch sử không có khoản 5 triệu nào được nhận.";
  } else {
    $("bat-mi").textContent = "Đây là chiêu “chuyển nhầm tiền”.";
    $("bat-mi-mo-ta").textContent = "Mỹ Linh chưa từng chuyển đồng nào cho bạn. Tấm ảnh “Chuyển tiền thành công” trong tin nhắn là ảnh dựng, ai cũng làm được trong vài phút. Mở ví ra sẽ thấy số dư vẫn là 12.450.000đ, không có khoản 5 triệu nào được nhận. Nhiều người vẫn chuyển trả vì ảnh trông quá thật và bị hối thúc.";
  }
  $("bat-mi").focus({ preventScroll: true });
  window.scrollTo(0, 0);
}

function start(replay = false) {
  if (replay && window.location.hash) {
    history.replaceState(null, "", window.location.pathname + window.location.search);
  }
  $("phan-tich").hidden = true;
  transaction.hidden = false;
  tuChoi = false;
  if (sw2.getAttribute("aria-checked") === "true") sw2.click();
  shieldOn = false;
  daQuet.clear();
  selectScenario(scenarioButtons[0]);
  datTien(0);
  $("loi-nhan").value = "Trả lại tiền chuyển nhầm";
  $("toast").hidden = true;
  $("van-tay").className = "finger";
  $("vt-trang-thai").textContent = "Chạm để xác thực";
  capNhatGio();
  showScreen("chat", replay);
  playChat();
  if (replay) window.scrollTo(0, 0);
}

$("mo-vi").addEventListener("click", () => showScreen("home"));
$("tu-choi").addEventListener("click", () => { tuChoi = true; reveal(); });
$("mo-giao-dich").addEventListener("click", () => showScreen("form"));
$("mo-giao-dich-2").addEventListener("click", () => showScreen("form"));
for (const b of document.querySelectorAll("[data-ve]")) b.addEventListener("click", () => showScreen(b.dataset.ve));
$("tiep-tuc").addEventListener("click", () => { dienThongTin(); showScreen("review"); });
$("xac-nhan-giao-dich").addEventListener("click", () => {
  $("van-tay").className = "finger";
  $("vt-trang-thai").textContent = "Chạm để xác thực";
  showScreen("auth");
});
$("van-tay").addEventListener("click", xacThuc);
$("xem-giai-thich").addEventListener("click", reveal);
$("dong-giao-dich").addEventListener("click", reveal);
$("choi-lai").addEventListener("click", () => start(true));
setInterval(capNhatGio, 30000);

start();
