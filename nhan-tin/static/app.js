"use strict";
/* Chạm: nhắn tin 1–1 bằng polling, Lá chắn tự phân tích khi có tin mới (chỉ khi người dùng đã đồng ý). */

const $ = (s, r = document) => r.querySelector(s);
const TEN_BUOC = ["Tiếp cận", "Tạo lòng tin", "Gây áp lực", "Đòi tiền, mã, link", "Đã làm theo"];
// Nói bằng lời thường, theo việc kẻ lừa đang làm với người dùng (thay cho "bước 4/5").
const BUOC_NGAN = ["Làm quen", "Tạo lòng tin", "Gây áp lực", "Đòi tiền/mã", "Bạn đã làm theo"];
const BUOC_GON = ["Đang làm quen", "Đang tạo lòng tin", "Đang gây áp lực", "Đang đòi tiền/mã", "Bạn đã làm theo"];
const BUOC_MO_TA = [
  "Họ đang làm quen, tiếp cận bạn",
  "Họ đang tạo lòng tin với bạn",
  "Họ đang gây áp lực, hối thúc hoặc bắt bạn giữ bí mật",
  "Họ đang đòi tiền, mã OTP, bấm link hoặc cài app",
  "Bạn đã làm theo yêu cầu của họ. Họ sẽ còn đòi thêm",
];
const MUC = { an_toan: 0, can_than: 1, nguy_hiem: 2 };
const LA_CAM_UNG = matchMedia("(pointer:coarse)").matches;

const IC = {
  khien: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 3l7 3v5c0 4.5-3 8.3-7 9.6C8 19.3 5 15.5 5 11V6Z" fill="none" stroke="currentColor" stroke-width="2" stroke-linejoin="round"/></svg>',
  khienOk: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 3l7 3v5c0 4.5-3 8.3-7 9.6C8 19.3 5 15.5 5 11V6Z" fill="none" stroke="currentColor" stroke-width="2" stroke-linejoin="round"/><path d="M9 12l2 2 4-4.5" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg>',
  khienCanh: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 2.5l7.5 3.2v5.4c0 4.8-3.2 8.8-7.5 10.2-4.3-1.4-7.5-5.4-7.5-10.2V5.7Z" fill="currentColor"/><path d="M12 7.5v5.5" stroke="#fff" stroke-width="2.4" stroke-linecap="round"/><circle cx="12" cy="16.3" r="1.4" fill="#fff"/></svg>',
  khienTat: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 3l7 3v5c0 4.5-3 8.3-7 9.6C8 19.3 5 15.5 5 11V6Z" fill="none" stroke="currentColor" stroke-width="2" stroke-linejoin="round"/><path d="M4 4l16 16" stroke="currentColor" stroke-width="2" stroke-linecap="round"/></svg>',
  goi: '<svg viewBox="0 0 24 24" aria-hidden="true" style="width:18px;height:18px"><path d="M6.6 10.8a15.2 15.2 0 0 0 6.6 6.6l2.2-2.2a1 1 0 0 1 1-.25 11.4 11.4 0 0 0 3.6.57 1 1 0 0 1 1 1V20a1 1 0 0 1-1 1A17 17 0 0 1 3 4a1 1 0 0 1 1-1h3.5a1 1 0 0 1 1 1c0 1.25.2 2.45.57 3.57a1 1 0 0 1-.25 1Z" fill="currentColor"/></svg>',
  xuong: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6 9l6 6 6-6" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/></svg>',
  len: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6 15l6-6 6 6" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/></svg>',
  goiY: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 3l7 3v5c0 4.5-3 8.3-7 9.6C8 19.3 5 15.5 5 11V6Z" fill="currentColor"/></svg>',
  ghim: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M14.5 3.5l6 6-2.2.8-3.6 3.6.3 3.8-1.5 1.5-3.6-3.6L5 20l-1-1 4.4-4.9-3.6-3.6L6.3 9l3.8.3 3.6-3.6Z" fill="currentColor"/></svg>',
  tatBao: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6 16V11a6 6 0 0 1 9.5-4.9M18 11v5l1.5 2H6m4 2a2 2 0 0 0 4 0M4 4l16 16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg>',
  canh: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 3 2 20h20L12 3Z" fill="none" stroke="currentColor" stroke-width="2" stroke-linejoin="round"/><path d="M12 10v4" stroke="currentColor" stroke-width="2" stroke-linecap="round"/><circle cx="12" cy="17" r="1.2" fill="currentColor"/></svg>',
};

const S = {
  toi: null, ds: [], htId: null, the: 0, tab: "tin", loiMoi: 0, ban: null,
  tin: [], cho: [], lastId: 0, cb: 0, canhBao: null, doiPhuong: null,
  qh: null, tuyChon: { ghim: false, tat_bao: false }, phongTap: null,
  laChan: { tai_khoan: false, hoi_thoai: true },
  dangPhanTich: false, loiPhanTich: false, hen: null, luiDen: 0, dangTai: false,
};
const laKhach = () => !!(S.toi && S.toi.loai === "khach");
const laBot = () => !!(S.doiPhuong && S.doiPhuong.loai === "bot");

/* "2 giờ trước", "5 ngày trước"… để người dùng biết tài khoản kia mới tạo hay đã lâu. */
function truoc(ms) {
  const p = Math.max(0, (Date.now() - ms) / 60000);
  if (p < 2) return "vừa xong";
  if (p < 60) return `${Math.round(p)} phút trước`;
  if (p < 1440) return `${Math.round(p / 60)} giờ trước`;
  if (p < 43200) return `${Math.round(p / 1440)} ngày trước`;
  return "từ " + new Date(ms).toLocaleDateString("vi-VN", { month: "2-digit", year: "numeric" });
}
const MOI_TAO = 7 * 864e5;

/* ───────── tiện ích ───────── */
function el(tag, cls, text) {
  const e = document.createElement(tag);
  if (cls) e.className = cls;
  if (text != null) e.textContent = text;
  return e;
}
function nut(text, cls, onclick) {
  const b = el("button", "nut " + (cls || ""), text);
  b.type = "button";
  if (onclick) b.addEventListener("click", onclick);
  return b;
}
class LoiApi extends Error { constructor(status, msg) { super(msg); this.status = status; } }
async function api(path, { method = "GET", body } = {}) {
  let r;
  try {
    r = await fetch(path, {
      method, credentials: "same-origin",
      headers: body ? { "Content-Type": "application/json" } : {},
      body: body ? JSON.stringify(body) : undefined,
    });
  } catch { throw new LoiApi(0, "Mất kết nối mạng, thử lại nhé."); }
  let data = null;
  try { data = await r.json(); } catch { /* không phải JSON */ }
  if (r.status === 401 && !path.startsWith("/api/dang-")) { veManDangNhap(); throw new LoiApi(401, "Cần đăng nhập."); }
  if (!r.ok) {
    const msg = data && typeof data.detail === "string" ? data.detail
      : r.status === 422 ? "Thông tin chưa hợp lệ, kiểm tra lại nhé." : "Có lỗi xảy ra, thử lại nhé.";
    throw new LoiApi(r.status, msg);
  }
  return data;
}
const MAU = ["#9d0a5b", "#2563eb", "#0f7a55", "#b45309", "#7c3aed", "#0e7490", "#be123c", "#4d7c0f"];
function avatar(e, ten, khoa) {
  const chu = ((ten || "?").trim().split(/\s+/).pop() || "?")[0].toUpperCase();
  let h = 0; for (const c of khoa || ten) h = (h * 31 + c.charCodeAt(0)) >>> 0;
  e.textContent = chu; e.style.background = MAU[h % MAU.length];
  return e;
}
function gio(ms) { return new Date(ms).toLocaleTimeString("vi-VN", { hour: "2-digit", minute: "2-digit" }); }
function ngayKhac(ms) {
  const d = new Date(ms), h = new Date();
  return Math.round((new Date(h.getFullYear(), h.getMonth(), h.getDate()) - new Date(d.getFullYear(), d.getMonth(), d.getDate())) / 864e5);
}
function nhanNgay(ms) {
  const n = ngayKhac(ms);
  if (n === 0) return "Hôm nay";
  if (n === 1) return "Hôm qua";
  return new Date(ms).toLocaleDateString("vi-VN", { day: "2-digit", month: "2-digit", year: "numeric" });
}
function gioNgan(ms) {
  return ngayKhac(ms) === 0 ? gio(ms) : new Date(ms).toLocaleDateString("vi-VN", { day: "2-digit", month: "2-digit" });
}
let henTB;
function thongBao(text) {
  const t = $("#thong-bao"); t.textContent = text; t.hidden = false;
  clearTimeout(henTB); henTB = setTimeout(() => { t.hidden = true; }, 3200);
}
function moNgan(id) { $(id).hidden = false; }
function dongNgan(id) { $(id).hidden = true; }
document.addEventListener("click", (e) => {
  const d = e.target.closest("[data-dong]");
  if (d) d.closest(".ngan,.hop").hidden = true;
});
document.addEventListener("keydown", (e) => {
  if (e.key !== "Escape") return;
  if (!$("#menu-chat").hidden) { dongMenu(); $("#nut-menu-chat").focus(); return; }
  for (const id of ["#hop-thoai", "#ngan-chi-tiet", "#ngan-cai-dat"]) if (!$(id).hidden) { $(id).hidden = true; return; }
  $("#kq-tim").hidden = true;
});

/* Hộp thoại chung: trả về phần thân để gắn nội dung. */
function hopThoai(tieuDe) {
  $("#hop-tieu-de").textContent = tieuDe;
  const than = $("#hop-noi-dung"); than.replaceChildren();
  moNgan("#hop-thoai");
  return than;
}

/* ───────── đăng nhập ───────── */
let cheDo = "dn";
function datCheDo(m) {
  cheDo = m;
  $("#tab-dn").setAttribute("aria-selected", m === "dn");
  $("#tab-dk").setAttribute("aria-selected", m === "dk");
  for (const x of document.querySelectorAll(".chi-dk")) x.hidden = m !== "dk";
  $("[name=ten_hien_thi]").required = m === "dk";
  $("[name=mat_khau]").autocomplete = m === "dk" ? "new-password" : "current-password";
  $("#nut-auth").textContent = m === "dk" ? "Tạo tài khoản" : "Đăng nhập";
  $("#loi-auth").textContent = "";
}
$("#tab-dn").onclick = () => datCheDo("dn");
$("#tab-dk").onclick = () => datCheDo("dk");
$("#form-auth").addEventListener("submit", async (e) => {
  e.preventDefault();
  const f = new FormData(e.target), b = $("#nut-auth");
  const body = { so_dien_thoai: f.get("so_dien_thoai").trim(), mat_khau: f.get("mat_khau") };
  if (cheDo === "dk") body.ten_hien_thi = f.get("ten_hien_thi").trim();
  b.disabled = true; $("#loi-auth").textContent = "";
  try {
    S.toi = await api(cheDo === "dk" ? "/api/dang-ky" : "/api/dang-nhap", { method: "POST", body });
    e.target.reset();
    vaoUngDung(cheDo === "dk");
  } catch (err) { $("#loi-auth").textContent = err.message; }
  finally { b.disabled = false; }
});
/* Dùng thử: tạo tài khoản khách (có vài bot đóng vai kẻ lừa nhắn tới), hỏi đồng ý bật Lá chắn. */
$("#nut-khach").addEventListener("click", async (e) => {
  const b = e.currentTarget; b.disabled = true; $("#loi-auth").textContent = "";
  try {
    S.toi = await api("/api/khach", { method: "POST" });
    vaoUngDung(true);
  } catch (err) { $("#loi-auth").textContent = err.message; }
  finally { b.disabled = false; }
});

function veManDangNhap() {
  clearTimeout(henDs); clearTimeout(henChat); clearTimeout(S.hen);
  S.toi = null; S.htId = null; S.the++;
  $("#ung-dung").hidden = true; $("#man-dang-nhap").hidden = false;
  document.title = "Chạm";
  if (location.hash === "#dang-ky") { datCheDo("dk"); history.replaceState(null, "", location.pathname); }
}

function vaoUngDung(moiTao) {
  $("#man-dang-nhap").hidden = true; $("#ung-dung").hidden = false;
  Object.assign(S, { ds: [], ban: null, loiMoi: 0 });
  document.body.classList.toggle("khach", laKhach());
  veToi(); datTab("tin"); vongDs();
  const khoa = "cham_da_hoi_la_chan_" + S.toi.id;
  if (!S.toi.la_chan.bat && (moiTao || !localStorage.getItem(khoa))) {
    localStorage.setItem(khoa, "1");
    moiBatLaChan();
  }
}

function veToi() {
  avatar($("#toi-avatar"), S.toi.ten_hien_thi, "u" + S.toi.id);
  $("#toi-ten").textContent = laKhach() ? "Khách (dùng thử)" : S.toi.ten_hien_thi;
  const s = $("#toi-la-chan");
  s.className = S.toi.la_chan.bat ? "bat" : "";
  s.innerHTML = S.toi.la_chan.bat ? IC.khienOk : IC.khienTat;
  s.append(S.toi.la_chan.bat ? "Lá chắn đang bật" : "Lá chắn đang tắt");
  for (const svg of s.querySelectorAll("svg")) { svg.style.width = "14px"; svg.style.height = "14px"; }
}

/* ───────── cột trái: tab Tin nhắn / Bạn bè ───────── */
function datTab(t) {
  if (laKhach()) t = "tin";
  S.tab = t;
  for (const b of document.querySelectorAll(".tab-trai [role=tab]")) b.setAttribute("aria-selected", String(b.dataset.tab === t));
  $("#ds-hoi-thoai").hidden = t !== "tin";
  $("#khung-ban").hidden = t !== "ban";
  $("#khung-tim").hidden = laKhach();
  $("#ds-trong").hidden = t !== "tin" || S.ds.length > 0;
  $("#kq-tim").hidden = true;
  if (t === "tin") veDs();
  if (t === "ban") { veBanBe(); taiBanBe(); }
}
for (const b of document.querySelectorAll(".tab-trai [role=tab]")) b.addEventListener("click", () => datTab(b.dataset.tab));

let henDs;
async function vongDs() {
  clearTimeout(henDs);
  if (!S.toi) return;
  try {
    await taiDs();
    if (S.tab === "ban") await taiBanBe();
  } catch { /* thử lại vòng sau */ }
  if (S.toi) henDs = setTimeout(vongDs, document.hidden ? 10000 : 4000);
}
async function taiDs() {
  const r = await api("/api/hoi-thoai");
  S.ds = r.ds;
  if (r.loi_moi !== S.loiMoi) { S.loiMoi = r.loi_moi; if (S.tab === "ban") taiBanBe(); }
  const so = $("#so-loi-moi"); so.hidden = !S.loiMoi; so.textContent = S.loiMoi;
  veDs();
}
function veDs() {
  const ul = $("#ds-hoi-thoai"); ul.replaceChildren();
  const trong = $("#ds-trong");
  trong.hidden = S.tab !== "tin" || S.ds.length > 0;
  trong.replaceChildren();
  if (laKhach()) trong.append("Đang chờ tin nhắn tới…");
  else trong.append("Chưa có cuộc trò chuyện nào.", el("br"), "Nhập số điện thoại của bạn bè ở ô phía trên để bắt đầu.");
  let tong = 0;
  for (const h of S.ds) {
    const dangMo = h.id === S.htId;
    const chuaDoc = dangMo ? 0 : h.chua_doc;
    if (!h.tat_bao) tong += chuaDoc;
    const li = el("li"), b = el("button");
    b.type = "button";
    if (dangMo) b.setAttribute("aria-current", "true");
    if (chuaDoc && !h.tat_bao) b.classList.add("chua-doc");
    b.append(avatar(el("span", "anh-dai-dien"), h.doi_phuong.ten_hien_thi, "u" + h.doi_phuong.id));
    const giua = el("div", "ht-giua");
    const d1 = el("div", "ht-dong");
    d1.append(el("b", null, h.doi_phuong.ten_hien_thi));
    if (h.tin_cuoi) d1.append(el("time", null, gioNgan(h.tin_cuoi.tao_luc)));
    const d2 = el("div", "ht-dong");
    d2.append(el("span", "ht-tin", h.tin_cuoi ? (h.tin_cuoi.cua_toi ? "Bạn: " : "") + h.tin_cuoi.noi_dung : "Bắt đầu trò chuyện"));
    if (h.muc_do && h.muc_do !== "an_toan") {
      const c = el("span", "dau-canh-bao " + h.muc_do); c.innerHTML = IC.khienCanh;
      c.title = h.muc_do === "nguy_hiem" ? "Lá chắn: có dấu hiệu lừa đảo" : "Lá chắn: có điểm cần để ý";
      d2.append(c);
    }
    if (h.tat_bao) { const m = el("span", "dau-nho"); m.innerHTML = IC.tatBao; m.title = "Đã tắt thông báo"; d2.append(m); }
    if (h.ghim) { const g = el("span", "dau-nho"); g.innerHTML = IC.ghim; g.title = "Đã ghim"; d2.append(g); }
    if (chuaDoc) d2.append(el("span", "so-chua-doc" + (h.tat_bao ? " tat" : ""), chuaDoc > 99 ? "99+" : String(chuaDoc)));
    giua.append(d1, d2); b.append(giua);
    b.addEventListener("click", () => moHoiThoai(h.id));
    li.append(b); ul.append(li);
  }
  const loiMoi = laKhach() ? 0 : S.loiMoi;
  document.title = tong + loiMoi ? `(${tong + loiMoi}) Chạm` : "Chạm";
}

/* Hàng người dùng dùng chung cho kết quả tìm, bạn bè, lời mời. */
function hangNguoi(u, phu, ...nuts) {
  const d = el("div", "hang-nguoi");
  const ten = el("span", "ten"); ten.append(el("b", null, u.ten_hien_thi), el("small", null, phu || u.sdt_an));
  const hn = el("span", "hn-nut"); hn.append(...nuts);
  d.append(avatar(el("span", "anh-dai-dien"), u.ten_hien_thi, "u" + u.id), ten, hn);
  return d;
}
async function nhanTinVoi(id) {
  try {
    const r = await api("/api/hoi-thoai", { method: "POST", body: { voi_id: id } });
    await taiDs(); moHoiThoai(r.id);
  } catch (err) { thongBao(err.message); }
}
async function hanhDongBan(id, hanh_dong, thongDiep) {
  try {
    const r = await api(`/api/ban-be/${id}`, { method: "POST", body: { hanh_dong } });
    if (thongDiep) thongBao(thongDiep);
    if (S.doiPhuong && S.doiPhuong.id === id && S.qh) { Object.assign(S.qh, r.quan_he); veThanhQH(); }
    taiBanBe(); taiDs();
    return r.quan_he;
  } catch (err) { thongBao(err.message); return null; }
}
/* Nút kết bạn theo trạng thái hiện tại. */
function nutKetBan(u, qh, sauKhi) {
  const xong = (q) => { if (q && sauKhi) sauKhi(q); };
  if (qh.ban === "ban") return nut("Bạn bè ✓", "nho nhe", null);
  if (qh.ban === "da_gui") return nut("Thu hồi lời mời", "nho", async () => xong(await hanhDongBan(u.id, "huy", "Đã thu hồi lời mời.")));
  if (qh.ban === "cho_toi") return nut("Đồng ý kết bạn", "nho chinh", async () => xong(await hanhDongBan(u.id, "chap_nhan", `Bạn và ${u.ten_hien_thi} đã là bạn bè.`)));
  return nut("Kết bạn", "nho chinh", async () => xong(await hanhDongBan(u.id, "moi", `Đã gửi lời mời kết bạn tới ${u.ten_hien_thi}.`)));
}

/* tìm bạn: chỉ theo ĐỦ số điện thoại, giống Zalo */
let henTim;
function veKqTim(ds) {
  const box = $("#kq-tim");
  box.replaceChildren();
  if (!ds.length) box.append(el("p", null, "Số này chưa dùng Chạm."));
  for (const u of ds) {
    const ve = (qh) => {
      u.quan_he = qh;
      const nuts = [];
      if (qh.toi_chan) nuts.push(nut("Bỏ chặn", "nho", () => boChan(u)));
      else {
        nuts.push(nutKetBan(u, qh, ve));
        nuts.push(nut("Nhắn tin", "nho", () => { $("#o-tim").value = ""; box.hidden = true; nhanTinVoi(u.id); }));
      }
      const hang = hangNguoi(u, qh.toi_chan ? "Bạn đã chặn người này" : u.sdt_an, ...nuts);
      if (cu) cu.replaceWith(hang); else box.append(hang);
      cu = hang;
    };
    let cu = null;
    ve(u.quan_he);
  }
  box.hidden = false;
}
$("#o-tim").addEventListener("input", (e) => {
  clearTimeout(henTim);
  const q = e.target.value.trim(), box = $("#kq-tim");
  if (!q) { box.hidden = true; return; }
  if (q.replace(/\D/g, "").length < 10) {
    box.replaceChildren(el("p", null, "Nhập đủ số điện thoại của bạn bè để tìm, ví dụ 0901 234 567."));
    box.hidden = false; return;
  }
  henTim = setTimeout(async () => {
    try { veKqTim(await api("/api/tim?q=" + encodeURIComponent(q))); } catch (err) { thongBao(err.message); }
  }, 250);
});
// Giữ ô kết quả khi bấm nút bên trong; bấm ra ngoài thì đóng.
$("#kq-tim").addEventListener("mousedown", (ev) => ev.preventDefault());
$("#o-tim").addEventListener("blur", () => setTimeout(() => { if (!$("#kq-tim").matches(":hover")) $("#kq-tim").hidden = true; }, 150));
document.addEventListener("click", (e) => {
  if (!e.target.closest(".tim")) $("#kq-tim").hidden = true;
});

/* ───────── Bạn bè ───────── */
async function taiBanBe() {
  if (laKhach()) return;
  try { S.ban = await api("/api/ban-be"); } catch { return; }
  if (S.tab === "ban") veBanBe();
}
function veBanBe() {
  const k = $("#khung-ban"); k.replaceChildren();
  const b = S.ban;
  if (!b) { k.append(el("p", "ds-trong", "Đang tải…")); return; }
  const nhom = (tieuDe, ...noi) => { const s = el("section", "nhom-ban"); s.append(el("h3", null, tieuDe), ...noi); k.append(s); };
  if (b.loi_moi_den.length) {
    nhom(`Lời mời kết bạn (${b.loi_moi_den.length})`, ...b.loi_moi_den.map((u) => hangNguoi(u, `${u.sdt_an} · ${truoc(u.luc)}`,
      nut("Đồng ý", "nho chinh", () => hanhDongBan(u.id, "chap_nhan", `Bạn và ${u.ten_hien_thi} đã là bạn bè.`)),
      nut("Xoá", "nho", () => hanhDongBan(u.id, "tu_choi", "Đã xoá lời mời.")))));
  }
  if (b.loi_moi_di.length) {
    nhom(`Đã gửi lời mời (${b.loi_moi_di.length})`, ...b.loi_moi_di.map((u) => hangNguoi(u, `${u.sdt_an} · đang chờ`,
      nut("Thu hồi", "nho", () => hanhDongBan(u.id, "huy", "Đã thu hồi lời mời.")))));
  }
  if (b.ban.length) {
    nhom(`Bạn bè (${b.ban.length})`, ...b.ban.map((u) => {
      const h = hangNguoi(u, u.sdt_an, nut("Nhắn tin", "nho", () => nhanTinVoi(u.id)));
      h.classList.add("bam-duoc");
      h.addEventListener("click", (e) => { if (!e.target.closest("button")) moHoSo(u.id); });
      return h;
    }));
  } else {
    k.append(el("p", "ds-trong", "Chưa có bạn bè. Nhập đủ số điện thoại ở ô phía trên rồi bấm “Kết bạn”. Người lạ nhắn cho bạn sẽ được đánh dấu rõ."));
  }
  if (b.da_chan.length) {
    const d = el("details", "nhom-ban da-chan");
    d.append(el("summary", null, `Đã chặn (${b.da_chan.length})`),
      ...b.da_chan.map((u) => hangNguoi(u, u.bao_cao ? `${u.sdt_an} · đã báo cáo lừa đảo` : u.sdt_an,
        nut("Bỏ chặn", "nho", () => boChan(u)))));
    k.append(d);
  }
}

/* Đoạn chat với bot (tài khoản dùng thử): xoá sạch, bot nhắn lại từ đầu. */
async function lamLai(hid) {
  try {
    await api(`/api/hoi-thoai/${hid}/lam-lai`, { method: "POST" });
    localStorage.removeItem(`cham_da_bao_${S.toi.id}_${hid}`);
    if (S.htId === hid) moHoiThoai(hid, false);
    taiDs();
  } catch (e) { thongBao(e.message); }
}

/* ───────── khung chat ───────── */
function moHoiThoai(id, themLichSu = true) {
  S.the++; clearTimeout(S.hen); clearTimeout(S.henBot); S.henBot = null;
  Object.assign(S, { htId: id, tin: [], cho: [], lastId: 0, cb: 0, canhBao: null, dangPhanTich: false, loiPhanTich: false, soLanLoi: 0, hen: null, luiDen: 0, dangTai: false, thuGon: false,
    qh: null, phongTap: null });
  const h = S.ds.find((x) => x.id === id);
  S.doiPhuong = h ? { ...h.doi_phuong, da_doc_den: 0 } : null;
  S.tuyChon = h ? { ghim: h.ghim, tat_bao: h.tat_bao } : { ghim: false, tat_bao: false };
  veDauChat(); dongMenu();
  $("#chua-chon").hidden = true; $("#khung-chat").hidden = false;
  $("#ds-tin").replaceChildren(); $("#bang-canh-bao").hidden = true; $("#goi-y").hidden = true;
  $("#thanh-qh").hidden = true; $("#khoa-soan").hidden = true; $("#form-gui").hidden = false;
  document.body.classList.add("dang-chat");
  if (themLichSu && matchMedia("(max-width:760px)").matches) history.pushState({ ht: id }, "");
  veDs();
  if (!LA_CAM_UNG) $("#o-soan").focus();
  vongChat(true);
}
function quayLai() {
  S.the++; S.htId = null; clearTimeout(S.hen); clearTimeout(S.henBot); S.henBot = null; clearTimeout(henChat); dongMenu();
  document.body.classList.remove("dang-chat");
  $("#khung-chat").hidden = true; $("#chua-chon").hidden = false;
  veDs();
}
$("#nut-quay-lai").addEventListener("click", () => {
  if (history.state && history.state.ht) history.back(); else quayLai();
});
addEventListener("popstate", () => { if (S.htId) quayLai(); });

function veDauChat() {
  const d = S.doiPhuong;
  if (!d) return;
  $("#khung-chat").classList.toggle("la-bot", d.loai === "bot");
  avatar($("#chat-avatar"), d.ten_hien_thi, "u" + d.id);
  $("#chat-ten").textContent = d.ten_hien_thi;
  $("#chat-user").textContent = d.sdt_an;
}

let henChat;
async function vongChat(dau = false) {
  clearTimeout(henChat);
  if (!S.htId) return;
  try { await taiChat(dau); } catch { /* thử lại vòng sau */ }
  if (S.htId) henChat = setTimeout(vongChat, document.hidden ? 6000 : 1500);
}
document.addEventListener("visibilitychange", () => {
  if (!document.hidden && S.toi) { vongDs(); vongChat(); }
});

async function taiChat(dau = false) {
  if (S.dangTai) return;
  S.dangTai = true;
  const the = S.the, id = S.htId;
  try {
    const r = await api(`/api/hoi-thoai/${id}/tin?sau=${S.lastId}&cb=${S.cb}&doc=${document.hidden ? 0 : 1}`);
    if (the !== S.the) return;
    let moi = false;
    for (const t of r.tin) if (t.id > S.lastId) { S.tin.push(t); S.lastId = t.id; moi = true; }
    S.cho = S.cho.filter((c) => !(c.realId && c.realId <= S.lastId));
    const docCu = S.doiPhuong && S.doiPhuong.da_doc_den;
    S.doiPhuong = r.doi_phuong; veDauChat();
    S.laChan = r.la_chan;
    const goCu = !!(S.phongTap && S.phongTap.dang_go), ketCu = S.phongTap && S.phongTap.ket;
    const qhCu = JSON.stringify(S.qh);
    S.qh = r.quan_he; S.tuyChon = r.tuy_chon; S.phongTap = r.phong_tap;
    const doiTap = goCu !== !!(S.phongTap && S.phongTap.dang_go) || ketCu !== (S.phongTap && S.phongTap.ket);
    if (dau || doiTap || qhCu !== JSON.stringify(S.qh)) { veThanhQH(); veKhoaSoan(); }
    const cu = S.canhBao;
    if (!(r.la_chan.tai_khoan && r.la_chan.hoi_thoai)) { S.canhBao = null; S.cb = 0; }
    else if (r.canh_bao) { S.canhBao = r.canh_bao; S.cb = r.canh_bao.id; }
    if (dau || moi || doiTap || r.canh_bao || cu !== S.canhBao || docCu !== r.doi_phuong.da_doc_den) veTin(dau || doiTap);
    if (r.canh_bao || cu !== S.canhBao) veCanhBao(cu);
    veChip();
    if (r.can_phan_tich) henPhanTich(moi ? 2500 : 800, moi);
    if (S.phongTap && S.phongTap.can_tra_loi) henBot(moi ? 1500 : 600, moi);
  } finally { S.dangTai = false; }
}

/* Bot (tài khoản dùng thử): đợi người dùng ngừng nhắn một chút rồi cho AI đọc cả đoạn chat và trả lời. */
function henBot(ms, datLai) {
  if (S.botDangChay) return;
  if (S.henBot && !datLai) return;
  clearTimeout(S.henBot);
  S.henBot = setTimeout(chayBot, ms);
}
async function chayBot() {
  S.henBot = null;
  const the = S.the, id = S.htId;
  if (!id) return;
  S.botDangChay = true;
  try { await api(`/api/hoi-thoai/${id}/bot`, { method: "POST" }); } catch { /* lần hỏi sau sẽ thử lại */ }
  finally { S.botDangChay = false; if (the === S.the) taiChat(); }
}

/* Lá chắn: đợi người kia ngừng nhắn vài giây rồi mới phân tích (gom nhiều tin thành một lần). */
function henPhanTich(ms, datLai) {
  if (S.dangPhanTich || Date.now() < S.luiDen) return;
  if (S.hen && !datLai) return;
  clearTimeout(S.hen);
  S.hen = setTimeout(chayPhanTich, ms);
}
async function chayPhanTich() {
  S.hen = null;
  const the = S.the, id = S.htId;
  if (!id) return;
  S.dangPhanTich = true; veChip();
  try {
    const r = await api(`/api/hoi-thoai/${id}/phan-tich`, { method: "POST" });
    if (the !== S.the) return;
    S.loiPhanTich = false; S.soLanLoi = 0;
    if (r.canh_bao) {
      const cu = S.canhBao;
      S.canhBao = r.canh_bao; S.cb = r.canh_bao.id;
      veTin(); veCanhBao(cu);
    } else if (r.bo_qua === "nhanh") S.luiDen = Date.now() + 15000;
  } catch {
    if (the === S.the) {
      // AI quá tải: tự thử lại sau ~20 giây, tối đa 3 lần liên tiếp (tin mới tới vẫn kích hoạt lại).
      S.loiPhanTich = true; S.luiDen = Date.now() + 20000;
      S.soLanLoi = (S.soLanLoi || 0) + 1;
      if (S.soLanLoi <= 3) { clearTimeout(S.hen); S.hen = setTimeout(chayPhanTich, 20500); }
    }
  } finally {
    if (the === S.the) { S.dangPhanTich = false; veChip(); }
  }
}

function canhBaoHien() {
  const c = S.canhBao;
  return !!(c && !c.da_bo_qua && c.muc_do !== "an_toan" && S.laChan.tai_khoan && S.laChan.hoi_thoai);
}

function veChip() {
  const c = $("#chip-la-chan");
  let cls = "", ic = IC.khienTat, chu = "Lá chắn tắt";
  if (S.laChan.tai_khoan && S.laChan.hoi_thoai) {
    if (S.dangPhanTich) { cls = "bat dang-xem"; ic = IC.khien; chu = "Đang xem…"; }
    else if (S.loiPhanTich && !canhBaoHien()) { cls = "bat dang-xem"; ic = IC.khien; chu = "Đang thử lại…"; }
    else if (canhBaoHien()) { cls = S.canhBao.muc_do; ic = IC.khienCanh; chu = S.canhBao.muc_do === "nguy_hiem" ? "Nguy hiểm" : "Cần để ý"; }
    else { cls = "bat"; ic = IC.khienOk; chu = "Lá chắn bật"; }
  }
  c.className = "chip-la-chan " + cls;
  c.innerHTML = ic;
  c.append(el("span", "chu", chu));
  c.setAttribute("aria-label", "Lá chắn: " + chu);
}
$("#chip-la-chan").addEventListener("click", () => {
  if (!S.laChan.tai_khoan) moiBatLaChan();
  else moChiTiet();
});

/* tô câu trích trong bong bóng chat, dựng bằng DOM (không innerHTML nội dung người dùng) */
function dienChu(bong, text, trichs) {
  const goc = text.normalize("NFC"), thuong = goc.toLowerCase();
  const khoang = [];
  // AI thấy bản đã che ("[số đã che]"), nên tách câu trích tại các chỗ che rồi tô từng đoạn.
  for (const q of trichs) for (const doan of (q || "").split(/\[[^\]]*\]/)) {
    const k = doan.normalize("NFC").trim().toLowerCase();
    if (k.length < 4) continue;
    const i = thuong.indexOf(k);
    if (i >= 0) khoang.push([i, i + k.length]);
  }
  khoang.sort((a, b) => a[0] - b[0]);
  let vt = 0;
  for (const [a, b] of khoang) {
    if (a < vt) continue;
    if (a > vt) bong.append(goc.slice(vt, a));
    bong.append(el("mark", null, goc.slice(a, b)));
    vt = b;
  }
  if (vt < goc.length) bong.append(goc.slice(vt));
}

function veTin(cuonXuong = false) {
  const box = $("#ds-tin");
  const ganDay = box.scrollHeight - box.scrollTop - box.clientHeight < 120;
  box.replaceChildren();
  const cb = canhBaoHien() ? S.canhBao : null;
  const bc = new Map();
  if (cb) for (const b of cb.ket_qua.bang_chung || []) {
    if (b.tin_id == null) continue;
    if (!bc.has(b.tin_id)) bc.set(b.tin_id, []);
    bc.get(b.tin_id).push(b);
  }
  const ds = [...S.tin, ...S.cho];
  let idCuoiCuaToi = null;
  for (const t of S.tin) if (t.cua_toi) idCuoiCuaToi = t.id;
  let ngayTruoc = null;
  ds.forEach((t, i) => {
    const truoc = ds[i - 1], sau = ds[i + 1];
    const ng = nhanNgay(t.tao_luc);
    if (ng !== ngayTruoc) { box.append(el("div", "ngay", ng)); ngayTruoc = ng; }
    const lien = truoc && nhanNgay(truoc.tao_luc) === ng && truoc.cua_toi === t.cua_toi && t.tao_luc - truoc.tao_luc < 120000;
    const cuoiCum = !sau || sau.cua_toi !== t.cua_toi || sau.tao_luc - t.tao_luc >= 120000;
    const d = el("div", "tin" + (t.cua_toi ? " cua-toi" : "") + (lien ? " lien" : " dau-cum") + (t.cho ? " cho" : ""));
    if (typeof t.id === "number") d.dataset.id = t.id;
    const b = el("div", "bong");
    const dsBc = bc.get(t.id);
    if (dsBc) {
      d.classList.add("bang-chung", cb.muc_do);
      dienChu(b, t.noi_dung, dsBc.map((x) => x.trich));
    } else b.textContent = t.noi_dung;
    d.append(b);
    if (dsBc) for (const x of dsBc) {
      const ct = el("div", "chu-thich"); ct.innerHTML = IC.goiY; ct.append(el("span", null, x.giai_thich));
      d.append(ct);
    }
    if (t.cho) d.append(el("div", "gio", "Đang gửi…"));
    else if (cuoiCum) d.append(el("div", "gio", gio(t.tao_luc)));
    if (t.id === idCuoiCuaToi && !S.cho.length && S.doiPhuong) {
      d.append(el("div", "da-xem", S.doiPhuong.da_doc_den >= t.id ? "Đã xem" : "Đã gửi"));
    }
    box.append(d);
  });
  const pt = S.phongTap;
  if (pt && pt.dang_go) {
    const g = el("div", "tin dang-go dau-cum"); g.setAttribute("aria-label", `${S.doiPhuong.ten_hien_thi} đang soạn tin`);
    const b = el("div", "bong"); b.append(el("i"), el("i"), el("i")); g.append(b); box.append(g);
  }
  if (cuonXuong || ganDay) box.scrollTop = box.scrollHeight;
}

/* Thanh dưới đầu chat: "người lạ" (chưa là bạn bè) kèm tuổi tài khoản và số báo cáo. */
function veThanhQH() {
  const t = $("#thanh-qh"), qh = S.qh, d = S.doiPhuong;
  t.replaceChildren(); t.className = "thanh-qh";
  if (!qh || !d) { t.hidden = true; return; }
  if (qh.ban === "ban" || qh.nguoi_than || qh.toi_chan || qh.bi_chan) { t.hidden = true; return; }
  const ic = el("span", "tqh-ic"); ic.innerHTML = IC.canh;
  const p = el("p");
  if (qh.ban === "cho_toi") p.append(el("b", null, d.ten_hien_thi), " muốn kết bạn với bạn.");
  else if (qh.ban === "da_gui") p.append("Đã gửi lời mời kết bạn, đang chờ.");
  else p.append(el("b", null, "Người lạ"), ", không có trong danh sách bạn bè.");
  const moi = Date.now() - qh.tham_gia < MOI_TAO;
  p.append(" ", el("small", moi ? "canh" : null, Date.now() - qh.tham_gia < 120000 ? "Tài khoản vừa được tạo"
    : `Tài khoản ${moi ? "mới " : ""}tạo ${truoc(qh.tham_gia)}`));
  if (qh.so_bao_cao) p.append(" ", el("small", "canh", `· ${qh.so_bao_cao} người đã báo cáo lừa đảo`));
  if (moi || qh.so_bao_cao) t.classList.add("nghi");
  const hn = el("span", "hn-nut");
  if (!laKhach()) hn.append(nutKetBan(d, qh, (q) => { Object.assign(S.qh, q); veThanhQH(); }));
  if (qh.ban === "cho_toi") hn.append(nut("Xoá", "nho", () => hanhDongBan(d.id, "tu_choi", "Đã xoá lời mời.")));
  else hn.append(nut("Chặn", "nho", () => moChan(d, false)));
  t.append(ic, p, hn);
  t.hidden = false;
}

/* Đã chặn / bị chặn: thay ô soạn tin bằng một dòng giải thích. */
function veKhoaSoan() {
  const k = $("#khoa-soan"), qh = S.qh;
  const khoa = !!(qh && (qh.toi_chan || qh.bi_chan));
  $("#form-gui").hidden = khoa;
  k.hidden = !khoa;
  if (!khoa) { if (S.canhBao && canhBaoHien()) veGoiY(S.canhBao.ket_qua); return; }
  $("#goi-y").hidden = true;
  k.replaceChildren();
  if (qh.toi_chan) k.append(el("p", null, `Bạn đã chặn ${S.doiPhuong.ten_hien_thi}${qh.toi_bao_cao ? " và báo cáo lừa đảo" : ""}.`), nut("Bỏ chặn", "nho", () => boChan(S.doiPhuong)));
  else k.append(el("p", null, "Bạn không thể nhắn tin cho người này."));
}

function chuoiBuoc(cb) {
  // "Làm quen → Gây áp lực → Đòi tiền/mã": các giai đoạn Lá chắn đã thấy, theo thời gian.
  const ds = [];
  // Chỉ ghi khi giai đoạn tăng lên: kết quả AI giữa các lần có thể dao động, "leo thang" không đi lùi.
  for (const x of cb.lich_su || []) if (x.buoc > 0 && (!ds.length || x.buoc > ds[ds.length - 1])) ds.push(x.buoc);
  return ds.length > 1 ? ds.slice(-4).map((b) => BUOC_NGAN[b - 1]).join(" → ") : "";
}
function veCanhBao(cu) {
  const box = $("#bang-canh-bao");
  if (!canhBaoHien()) { box.hidden = true; $("#goi-y").hidden = true; return; }
  const cb = S.canhBao, kq = cb.ket_qua;
  const nangMuc = !cu || MUC[cb.muc_do] > MUC[cu.muc_do] || cb.buoc > cu.buoc;
  if (nangMuc) S.thuGon = false;  // mới cảnh báo hoặc tình hình xấu hơn: mở to để chắc chắn người dùng thấy
  box.className = "bang-canh-bao " + cb.muc_do + (S.thuGon ? " gon" : "");
  box.replaceChildren();
  const ic = el("span", "bieu-tuong"); ic.innerHTML = IC.khienCanh;
  if (S.thuGon) veCanhBaoGon(box, ic, cb);
  else veCanhBaoDay(box, ic, cb, kq);
  box.hidden = false;
  if (nangMuc) { const ds = $("#ds-tin"); ds.scrollTop = ds.scrollHeight; }  // bảng chiếm chỗ: giữ tin mới nhất trong tầm mắt
  if (nangMuc && cb.muc_do === "nguy_hiem" && navigator.vibrate) navigator.vibrate([120, 80, 120]);
  veGoiY(kq);
}

/* Bản thu gọn: một dòng, bấm để mở; vẫn giữ nút Gọi nếu đang bị cô lập mà chưa báo hết người thân. */
function veCanhBaoGon(box, ic, cb) {
  const mo = el("button", "cb-mo"); mo.type = "button";
  mo.setAttribute("aria-expanded", "false");
  // Dòng thu gọn chỉ giữ điều quan trọng nhất: họ đang làm gì. Khiên và màu đã báo mức độ.
  const nhanMuc = cb.muc_do === "nguy_hiem" ? "Lừa đảo" : "Cần để ý";
  mo.setAttribute("aria-label", `${nhanMuc}${cb.buoc > 0 ? ": " + BUOC_MO_TA[cb.buoc - 1] : ""}. Bấm để mở cảnh báo`);
  mo.append(el("b", null, cb.buoc > 0 ? BUOC_GON[cb.buoc - 1] : nhanMuc));
  const mui = el("span", "mui"); mui.innerHTML = IC.xuong; mo.append(mui);
  mo.addEventListener("click", () => { S.thuGon = false; veCanhBao(S.canhBao); });
  box.append(ic, mo);
  if (cb.ket_qua.co_lap && LA_CAM_UNG) {
    const nt = nguoiChuaBao();
    if (nt) {
      const a = nutLienLac(nt, "goi", null, { cls: "do nho", nhan: nt.ten_goi, icon: IC.goi });
      a.setAttribute("aria-label", `Gọi ${nt.ten_goi}`);
      box.append(a);
    }
  }
}
function thuGonCanhBao() {
  if (!canhBaoHien() || S.thuGon) return;
  S.thuGon = true; veCanhBao(S.canhBao);
}

function veCanhBaoDay(box, ic, cb, kq) {
  const gon = el("button", "nut-icon nut-thu-gon"); gon.type = "button";
  gon.setAttribute("aria-label", "Thu gọn cảnh báo"); gon.innerHTML = IC.len;
  gon.addEventListener("click", thuGonCanhBao);
  box.append(gon);
  const tieuDe = el("b", null, cb.muc_do === "nguy_hiem"
    ? "Cuộc trò chuyện này có dấu hiệu lừa đảo"
    : "Có điểm cần để ý trong cuộc trò chuyện này");
  const lyDo = el("p", "ly-do", kq.ly_do);
  const hang = el("div", "hang-nut");
  hang.append(nut("Xem chi tiết", cb.muc_do === "nguy_hiem" ? "do" : "chinh", moChiTiet));
  if (cb.muc_do === "nguy_hiem" && S.qh && !S.qh.toi_chan) hang.append(nut("Chặn và báo cáo", "", () => moChan(S.doiPhuong, true)));
  hang.append(nut("Không phải lừa đảo", "nhe", boQuaCanhBao));
  box.append(ic, tieuDe);
  if (cb.ten_the) box.append(el("p", null, `Giống chiêu “${cb.ten_the}”`));
  if (cb.buoc > 0) box.append(tienTrinh(cb));
  box.append(lyDo);
  if (kq.chen_lenh_ai) box.append(el("p", null, "Có tin nhắn tìm cách qua mặt hệ thống kiểm tra tự động. Đây là dấu hiệu rất đáng ngờ."));
  box.append(hang);
  if (kq.co_lap) box.append(khoiNguoiThan(cb));
}

/* Thanh 5 vạch + câu nói rõ kẻ lừa đang làm gì; số bước chỉ là chú thích nhỏ. */
function tienTrinh(cb) {
  const d = el("div", "tien-trinh");
  const vach = el("div", "vach"); vach.setAttribute("aria-hidden", "true");
  for (let i = 1; i <= 5; i++) vach.append(el("span", i < cb.buoc ? "qua" : i === cb.buoc ? "dang" : ""));
  const p = el("p");
  p.append(el("b", null, BUOC_MO_TA[cb.buoc - 1]), el("small", null, ` (giai đoạn ${cb.buoc}/5)`));
  d.append(vach, p);
  const cs = chuoiBuoc(cb);
  if (cs) d.append(el("small", "leo-thang", "Leo thang: " + cs));
  return d;
}

/* Gợi ý trả lời ngay trên ô soạn. */
function veGoiY(kq) {
  const goiY = $("#goi-y");
  goiY.replaceChildren();
  if (kq.cau_tra_loi_mau && !$("#form-gui").hidden) {
    const s = el("small"); s.innerHTML = IC.goiY; s.append(el("span", "nhan-goi-y", "Gợi ý trả lời:"));
    const b = el("button", null, kq.cau_tra_loi_mau); b.type = "button"; b.title = "Bấm để điền vào ô nhắn tin";
    b.addEventListener("click", () => dungCauTraLoi(kq.cau_tra_loi_mau));
    goiY.append(s, b); goiY.hidden = false;
  } else goiY.hidden = true;
}
function dungCauTraLoi(cau) {
  const o = $("#o-soan"); o.value = cau; tuGian(); o.focus();
  dongNgan("#ngan-chi-tiet");
}

async function boQuaCanhBao() {
  const cb = S.canhBao; if (!cb) return;
  try {
    await api(`/api/hoi-thoai/${S.htId}/bo-qua`, { method: "POST", body: { phan_tich_id: cb.id } });
    cb.da_bo_qua = true;
    dongNgan("#ngan-chi-tiet");
    veTin(); veCanhBao(cb); veChip(); taiDs();
    thongBao("Đã ẩn cảnh báo. Lá chắn sẽ báo lại nếu tình hình xấu hơn.");
  } catch (e) { thongBao(e.message); }
}

/* ───────── ngăn chi tiết Lá chắn ───────── */
function muc(tieuDe, ...noi) {
  const m = el("div", "muc"); m.append(el("h3", null, tieuDe), ...noi); return m;
}
function moChiTiet() {
  const than = $("#ct-noi-dung"); than.replaceChildren();
  const cb = S.canhBao, ten = S.doiPhuong ? S.doiPhuong.ten_hien_thi : "Người kia";
  if (cb && cb.muc_do !== "an_toan") {
    const kq = cb.ket_qua;
    const kl = el("div", "ket-luan " + cb.muc_do);
    kl.append(el("div", "nhan", cb.muc_do === "nguy_hiem" ? "Có dấu hiệu lừa đảo" : "Cần để ý"));
    kl.append(el("div", "chieu", cb.ten_the ? `Giống chiêu “${cb.ten_the}”` : kq.kich_ban === "khac" ? "Chiêu lừa mới, chưa có trong kho" : "Có điểm đáng ngờ"));
    if (cb.ten_nhom) kl.append(el("small", null, "Nhóm: " + cb.ten_nhom));
    if (cb.da_bo_qua) kl.append(el("p", null, "Bạn đã báo đây không phải lừa đảo."));
    than.append(kl);
    if (cb.buoc > 0) {
      const ol = el("ol", "lo-trinh");
      TEN_BUOC.forEach((t, i) => {
        const li = el("li", i + 1 < cb.buoc ? "qua" : i + 1 === cb.buoc ? "dang" : i + 1 === cb.buoc + 1 ? "tiep" : "", t);
        li.dataset.so = i + 1; ol.append(li);
      });
      const cs = chuoiBuoc(cb);
      than.append(muc("Họ đang làm gì với bạn", el("p", "mo-ta-buoc", BUOC_MO_TA[cb.buoc - 1]), ol,
        ...(cs ? [el("p", "ghi-chu", "Lá chắn theo dõi suốt cuộc trò chuyện: " + cs)] : [])));
    }
    than.append(muc("Vì sao", el("p", null, kq.ly_do)));
    if ((kq.bang_chung || []).length) {
      const ds = kq.bang_chung.map((b) => {
        const x = el("button", "bc"); x.type = "button";
        x.append(el("q", null, b.trich), el("span", null, b.giai_thich));
        x.addEventListener("click", () => denTin(b.tin_id));
        return x;
      });
      than.append(muc("Dấu hiệu trong tin nhắn", ...ds));
    }
    if (kq.buoc_tiep_theo) than.append(muc("Họ có thể làm tiếp", el("p", null, kq.buoc_tiep_theo)));
    if (kq.hanh_dong_xac_minh) than.append(muc("Việc nên làm ngay", el("p", null, kq.hanh_dong_xac_minh)));
    if (kq.cau_tra_loi_mau) {
      than.append(muc("Câu trả lời gợi ý", el("div", "tra-loi", kq.cau_tra_loi_mau),
        nut("Dùng câu này", "", () => dungCauTraLoi(kq.cau_tra_loi_mau))));
    }
    const hang = el("div", "hang-nut-doc");
    hang.append(nut("Báo cho người thân", kq.co_lap ? "chinh" : "", () => moCachKhac(tinChoNguoiThan(cb))));
    if (!cb.da_bo_qua) hang.append(nut("Không phải lừa đảo", "", boQuaCanhBao));
    than.append(hang);
  } else {
    const kl = el("div", "ket-luan an_toan");
    kl.append(el("div", "nhan", "Lá chắn đang bật"));
    kl.append(el("div", "chieu", cb ? "Chưa thấy dấu hiệu lừa đảo" : "Lá chắn đang theo dõi"));
    kl.append(el("p", null, "Lá chắn xem các tin nhắn mới trong cuộc trò chuyện này và báo ngay khi có điều đáng ngờ."));
    than.append(kl);
    if (cb && cb.ket_qua.hanh_dong_xac_minh) than.append(muc("Thói quen an toàn", el("p", null, cb.ket_qua.hanh_dong_xac_minh)));
  }
  // bật/tắt cho cuộc trò chuyện này
  const dong = el("div", "cai-dat-dong");
  const chu = el("div"); chu.append(el("b", null, "Lá chắn cho cuộc trò chuyện này"), el("p", null, "Tắt nếu đây là người bạn tin tưởng tuyệt đối, ví dụ bố mẹ."));
  const ct = el("button", "cong-tac"); ct.type = "button"; ct.setAttribute("role", "switch");
  ct.setAttribute("aria-checked", String(S.laChan.hoi_thoai)); ct.setAttribute("aria-label", "Lá chắn cho cuộc trò chuyện này");
  ct.addEventListener("click", async () => {
    const bat = !S.laChan.hoi_thoai;
    try {
      await api(`/api/hoi-thoai/${S.htId}/la-chan`, { method: "POST", body: { bat } });
      S.laChan.hoi_thoai = bat; S.cb = 0; S.canhBao = null;
      ct.setAttribute("aria-checked", String(bat));
      thongBao(bat ? "Đã bật Lá chắn cho cuộc trò chuyện này." : "Đã tắt Lá chắn cho cuộc trò chuyện này.");
      dongNgan("#ngan-chi-tiet");
      veTin(); veCanhBao(null); veChip(); taiChat(); taiDs();
    } catch (e) { thongBao(e.message); }
  });
  dong.append(chu, ct); than.append(dong);
  than.append(el("p", "ghi-chu", `Chỉ bạn thấy phần này. ${ten} không biết bạn đang bật Lá chắn. Lá chắn có thể nhầm, hãy coi đây là lời nhắc chứ không phải kết luận cuối cùng.`));
  moNgan("#ngan-chi-tiet");
}
function denTin(id) {
  dongNgan("#ngan-chi-tiet");
  const d = id != null && $(`.tin[data-id="${id}"]`);
  if (!d) return;
  d.scrollIntoView({ behavior: "smooth", block: "center" });
  d.classList.remove("nhay"); void d.offsetWidth; d.classList.add("nhay");
}

/* ───────── menu ⋮ của cuộc trò chuyện ───────── */
function dongMenu() { $("#menu-chat").hidden = true; $("#nut-menu-chat").setAttribute("aria-expanded", "false"); }
function moMenu() {
  const m = $("#menu-chat"), d = S.doiPhuong, qh = S.qh || {}, tc = S.tuyChon;
  if (!d) return;
  m.replaceChildren();
  const muc = (text, fn, cls) => {
    const b = el("button", cls || null, text); b.type = "button"; b.setAttribute("role", "menuitem");
    b.addEventListener("click", () => { dongMenu(); fn(); });
    m.append(b);
  };
  muc("Trang cá nhân", () => moHoSo(d.id));
  muc(tc.ghim ? "Bỏ ghim" : "Ghim lên đầu", () => datTuyChon({ ghim: !tc.ghim }, tc.ghim ? "Đã bỏ ghim." : "Đã ghim lên đầu danh sách."));
  muc(tc.tat_bao ? "Bật thông báo" : "Tắt thông báo", () => datTuyChon({ tat_bao: !tc.tat_bao },
    tc.tat_bao ? "Đã bật lại thông báo." : "Đã tắt thông báo. Lá chắn vẫn cảnh báo khi bạn mở cuộc trò chuyện."));
  if (laBot()) muc("Bắt đầu lại đoạn chat", () => lamLai(S.htId));
  else muc("Xoá cuộc trò chuyện", xoaHoiThoai);
  m.append(el("hr"));
  if (qh.toi_chan) muc("Bỏ chặn", () => boChan(d));
  else {
    muc("Chặn", () => moChan(d, false));
    if (!qh.toi_bao_cao) muc("Báo cáo lừa đảo", () => moChan(d, true), "nguy");
  }
  m.hidden = false; $("#nut-menu-chat").setAttribute("aria-expanded", "true");
  m.querySelector("button").focus();
}
$("#nut-menu-chat").addEventListener("click", () => { if ($("#menu-chat").hidden) moMenu(); else dongMenu(); });
document.addEventListener("click", (e) => { if (!e.target.closest("#menu-chat,#nut-menu-chat")) dongMenu(); });
$("#menu-chat").addEventListener("keydown", (e) => {
  if (e.key !== "ArrowDown" && e.key !== "ArrowUp") return;
  e.preventDefault();
  const ds = [...$("#menu-chat").querySelectorAll("button")], i = ds.indexOf(document.activeElement);
  ds[(i + (e.key === "ArrowDown" ? 1 : ds.length - 1)) % ds.length].focus();
});
for (const id of ["#nut-ho-so", "#chat-avatar"]) $(id).addEventListener("click", () => { if (S.doiPhuong) moHoSo(S.doiPhuong.id); });

async function datTuyChon(body, thongDiep) {
  try {
    await api(`/api/hoi-thoai/${S.htId}/tuy-chon`, { method: "POST", body });
    Object.assign(S.tuyChon, body); thongBao(thongDiep); taiDs();
  } catch (e) { thongBao(e.message); }
}

function xacNhan(tieuDe, noiDung, nhan, cls = "do") {
  return new Promise((xong) => {
    const than = hopThoai(tieuDe);
    than.append(el("p", null, noiDung));
    const h = el("div", "hop-nut");
    h.append(nut("Huỷ", "nhe", () => { dongNgan("#hop-thoai"); xong(false); }),
      nut(nhan, cls, () => { dongNgan("#hop-thoai"); xong(true); }));
    than.append(h);
  });
}

async function xoaHoiThoai() {
  const ten = S.doiPhuong.ten_hien_thi, id = S.htId;
  if (!await xacNhan("Xoá cuộc trò chuyện?", `Mọi tin nhắn với ${ten} và cảnh báo của Lá chắn sẽ bị xoá ở phía bạn. ${ten} vẫn giữ tin nhắn của họ.`, "Xoá")) return;
  try {
    await api(`/api/hoi-thoai/${id}/xoa`, { method: "POST" });
    localStorage.removeItem(`cham_da_bao_${S.toi.id}_${id}`);
    thongBao("Đã xoá cuộc trò chuyện.");
    if (S.htId === id) $("#nut-quay-lai").click();
    taiDs();
  } catch (e) { thongBao(e.message); }
}

/* Chặn (kèm tuỳ chọn báo cáo lừa đảo). */
function moChan(u, baoCao) {
  const bot = u.loai === "bot";
  const than = hopThoai(`Chặn ${u.ten_hien_thi}?`);
  than.append(el("p", null, bot
    ? `${u.ten_hien_thi} (tài khoản mẫu) sẽ dừng nhắn tin. Ngoài đời, chặn và báo cáo là việc nên làm ngay khi thấy dấu hiệu lừa đảo.`
    : `${u.ten_hien_thi} sẽ không nhắn tin, mời kết bạn hay tìm thấy bạn được nữa. Bạn bỏ chặn được bất cứ lúc nào trong mục Bạn bè.`));
  const l = el("label", "o-chon"), c = el("input"); c.type = "checkbox"; c.checked = baoCao;
  const ct = el("span"); ct.append(el("b", null, "Báo cáo đây là tài khoản lừa đảo"),
    el("small", null, "Người khác nhận tin từ tài khoản này sẽ thấy số người đã báo cáo."));
  l.append(c, ct); than.append(l);
  const h = el("div", "hop-nut");
  h.append(nut("Huỷ", "nhe", () => dongNgan("#hop-thoai")), nut(baoCao ? "Chặn và báo cáo" : "Chặn", "do", async (e) => {
    e.currentTarget.disabled = true;
    try {
      const r = await api(`/api/nguoi/${u.id}/chan`, { method: "POST", body: { chan: true, bao_cao: c.checked } });
      dongNgan("#hop-thoai");
      thongBao(c.checked ? `Đã chặn và báo cáo ${u.ten_hien_thi}. Cảm ơn bạn!` : `Đã chặn ${u.ten_hien_thi}.`);
      sauKhiChan(u, r.quan_he);
    } catch (err) { thongBao(err.message); e.target.disabled = false; }
  }));
  than.append(h);
  c.addEventListener("change", () => { h.lastChild.textContent = c.checked ? "Chặn và báo cáo" : "Chặn"; });
}
async function boChan(u) {
  try {
    const r = await api(`/api/nguoi/${u.id}/chan`, { method: "POST", body: { chan: false } });
    thongBao(`Đã bỏ chặn ${u.ten_hien_thi}.`);
    sauKhiChan(u, r.quan_he);
  } catch (e) { thongBao(e.message); }
}
function sauKhiChan(u, qh) {
  if (S.doiPhuong && S.doiPhuong.id === u.id) {
    S.qh = { ...S.qh, ...qh }; veThanhQH(); veKhoaSoan(); taiChat();
  }
  $("#kq-tim").hidden = true;
  taiDs(); taiBanBe();
}

/* Trang cá nhân của người kia: tuổi tài khoản, quan hệ, số báo cáo. */
async function moHoSo(id) {
  let u;
  try { u = await api(`/api/nguoi/${id}`); } catch (e) { thongBao(e.message); return; }
  const qh = u.quan_he, bot = u.loai === "bot";
  const than = hopThoai("Trang cá nhân");
  const hs = el("div", "ho-so");
  const t = el("div", "ho-so-ten"); t.append(el("b", null, u.ten_hien_thi), el("small", null, u.sdt_an));
  hs.append(avatar(el("span", "anh-dai-dien lon"), u.ten_hien_thi, "u" + u.id), t);
  than.append(hs);
  const ul = el("ul", "ho-so-tt");
  if (bot) ul.append(el("li", null, "Tài khoản mẫu (bot) do Chạm tạo để bạn dùng thử Lá chắn, không phải người thật. Mọi tên, số tài khoản bot đưa ra đều là giả."));
  else {
    const moi = Date.now() - u.tham_gia < MOI_TAO;
    ul.append(el("li", moi ? "canh" : null, `Tham gia Chạm ${truoc(u.tham_gia)}${moi ? " · tài khoản mới" : ""}`));
    ul.append(el("li", null, { ban: "Bạn bè", da_gui: "Bạn đã gửi lời mời kết bạn", cho_toi: "Người này muốn kết bạn với bạn" }[qh.ban] || "Chưa là bạn bè"));
    if (u.so_bao_cao) ul.append(el("li", "canh", `${u.so_bao_cao} người đã báo cáo tài khoản này là lừa đảo`));
  }
  if (qh.toi_chan) ul.append(el("li", null, qh.toi_bao_cao ? "Bạn đã chặn và báo cáo người này" : "Bạn đã chặn người này"));
  than.append(ul);
  const h = el("div", "hop-nut trai");
  if (!bot && !qh.toi_chan && !qh.bi_chan) {
    if (qh.ban === "ban") h.append(nut("Huỷ kết bạn", "nhe", async () => { if (await hanhDongBan(id, "huy", `Đã huỷ kết bạn với ${u.ten_hien_thi}.`)) moHoSo(id); }));
    else h.append(nutKetBan(u, qh, () => moHoSo(id)));
    if (!(S.doiPhuong && S.doiPhuong.id === id)) h.append(nut("Nhắn tin", "", () => { dongNgan("#hop-thoai"); nhanTinVoi(id); }));
  }
  if (qh.toi_chan) h.append(nut("Bỏ chặn", "", async () => { dongNgan("#hop-thoai"); boChan(u); }));
  else h.append(nut("Chặn", "", () => moChan(u, false)));
  h.append(nut("Đóng", "nhe", () => dongNgan("#hop-thoai")));
  than.append(h);
}

/* ───────── tài khoản ───────── */
function oNhap(nhan, loai, auto) {
  const l = el("label"), i = el("input");
  i.type = loai; if (auto) i.autocomplete = auto;
  l.append(el("span", null, nhan), i);
  return [l, i];
}
function moDoiTen() {
  const than = hopThoai("Đổi tên hiển thị");
  const f = el("div", "form-nt");
  const [l, i] = oNhap("Tên hiển thị", "text", "name"); i.maxLength = 40; i.value = S.toi.ten_hien_thi;
  const loi = el("p", "loi");
  f.append(l, loi); than.append(f);
  const h = el("div", "hop-nut");
  h.append(nut("Huỷ", "nhe", () => { dongNgan("#hop-thoai"); moNgan("#ngan-cai-dat"); }), nut("Lưu", "chinh", async () => {
    try {
      S.toi = await api("/api/toi", { method: "PUT", body: { ten_hien_thi: i.value } });
      veToi(); veCaiDat(); dongNgan("#hop-thoai"); thongBao("Đã đổi tên.");
    } catch (e) { loi.textContent = e.message; }
  }));
  than.append(h);
  setTimeout(() => { i.focus(); i.select(); }, 50);
}
function moDoiMatKhau() {
  const than = hopThoai("Đổi mật khẩu");
  const f = el("div", "form-nt");
  const [l1, cu] = oNhap("Mật khẩu hiện tại", "password", "current-password");
  const [l2, moi] = oNhap("Mật khẩu mới (ít nhất 6 ký tự)", "password", "new-password");
  const [l3, lai] = oNhap("Nhập lại mật khẩu mới", "password", "new-password");
  const loi = el("p", "loi");
  f.append(l1, l2, l3, loi); than.append(f);
  const h = el("div", "hop-nut");
  h.append(nut("Huỷ", "nhe", () => dongNgan("#hop-thoai")), nut("Đổi mật khẩu", "chinh", async () => {
    if (moi.value.length < 6) { loi.textContent = "Mật khẩu mới cần ít nhất 6 ký tự."; return; }
    if (moi.value !== lai.value) { loi.textContent = "Hai lần nhập mật khẩu mới chưa khớp."; return; }
    try {
      await api("/api/toi/mat-khau", { method: "POST", body: { cu: cu.value, moi: moi.value } });
      dongNgan("#hop-thoai"); thongBao("Đã đổi mật khẩu.");
    } catch (e) { loi.textContent = e.message; }
  }));
  than.append(h);
  setTimeout(() => cu.focus(), 50);
}
function moXoaTaiKhoan() {
  const than = hopThoai("Xoá tài khoản?");
  than.append(el("p", null, "Tài khoản, mọi cuộc trò chuyện (cả phía người kia), bạn bè và Vòng tròn tin cậy sẽ bị xoá vĩnh viễn. Không khôi phục được."));
  const f = el("div", "form-nt");
  const [l, mk] = oNhap("Nhập mật khẩu để xác nhận", "password", "current-password");
  const loi = el("p", "loi");
  f.append(l, loi); than.append(f);
  const h = el("div", "hop-nut");
  h.append(nut("Huỷ", "nhe", () => dongNgan("#hop-thoai")), nut("Xoá vĩnh viễn", "do", async () => {
    try {
      await api("/api/toi/xoa", { method: "POST", body: { mat_khau: mk.value } });
      location.reload();
    } catch (e) { loi.textContent = e.message; }
  }));
  than.append(h);
  setTimeout(() => mk.focus(), 50);
}
async function thoatKhach(dangKy) {
  if (!await xacNhan(dangKy ? "Tạo tài khoản thật?" : "Thoát dùng thử?",
    "Dữ liệu dùng thử (các đoạn chat, Vòng tròn tin cậy) sẽ bị xoá.", dangKy ? "Tiếp tục" : "Thoát", "chinh")) return;
  try { await api("/api/toi/xoa", { method: "POST", body: {} }); } catch { /* vẫn thoát */ }
  history.replaceState(null, "", location.pathname + (dangKy ? "#dang-ky" : ""));
  location.reload();
}

/* ───────── đồng ý & cài đặt ───────── */
function moiBatLaChan(sauKhiBat) {
  const than = hopThoai("Bật Lá chắn chống lừa đảo?");
  $("#hop-thoai .khien-lon")?.remove();
  const k = el("div", "khien-lon"); k.innerHTML = IC.khienOk;
  $("#hop-thoai .hop-the").prepend(k);
  const ul = el("ul");
  for (const d of [
    "Lá chắn tự đọc các tin nhắn gần nhất trong cuộc trò chuyện và báo cho bạn khi thấy dấu hiệu lừa đảo, kể cả khi bạn chưa kịp nghi ngờ.",
    "Trước khi phân tích, số điện thoại, số tài khoản, CCCD và email được che đi.",
    "Chỉ bạn thấy cảnh báo. Người đang nhắn với bạn không biết bạn bật Lá chắn.",
    "Tin nhắn và kết quả phân tích tự xoá sau 7 ngày. Bạn tắt được bất cứ lúc nào, hoặc tắt riêng cho từng cuộc trò chuyện.",
    "Lá chắn có thể nhầm. Hãy coi đó là lời nhắc, không phải kết luận cuối cùng.",
  ]) ul.append(el("li", null, d));
  than.append(ul);
  const hang = el("div", "hop-nut");
  hang.append(
    nut("Để sau", "nhe", () => { dongNgan("#hop-thoai"); k.remove(); }),
    nut("Đồng ý và bật", "chinh", async (e) => {
      e.target.disabled = true;
      try {
        S.toi = await api("/api/la-chan", { method: "POST", body: { bat: true, dong_y: true } });
        veToi(); dongNgan("#hop-thoai"); k.remove();
        thongBao("Đã bật Lá chắn. Chỉ bạn thấy cảnh báo.");
        S.cb = 0; if (S.htId) taiChat();
        if (sauKhiBat) sauKhiBat();
      } catch (err) { thongBao(err.message); e.target.disabled = false; }
    }),
  );
  than.append(hang);
  // dọn biểu tượng khi đóng bằng nền/Esc
  const obs = new MutationObserver(() => { if ($("#hop-thoai").hidden) { k.remove(); obs.disconnect(); } });
  obs.observe($("#hop-thoai"), { attributes: true, attributeFilter: ["hidden"] });
}

/* ───────── Vòng tròn tin cậy ───────── */
const TEN_KENH = { zalo: "Zalo", messenger: "Messenger", sms: "SMS", cham: "Chạm" };
const XUNG_HO = ["mình", "con", "em", "cháu", "anh", "chị", "tớ"];
const CO_CHIA_SE = typeof navigator.share === "function";
const CO_DANH_BA = "contacts" in navigator && "ContactsManager" in window;
const TIN_THU = "Đây là tin thử từ Lá chắn trên app Chạm. Nếu có ngày mình gửi tin báo có người lừa đảo, gọi cho mình ngay nhé.";
const TIN_MAU = "Có người nhắn tin bảo mình chuyển tiền và dặn không được kể với ai. Gọi cho mình ngay nhé.";

function dinhDangSdt(so) { return (so || "").replace(/^(\d{4})(\d{3})(\d{3})$/, "$1 $2 $3"); }

/* AI viết tin xưng "mình"; nhắn cho bố mẹ thì đổi thành "con" cho tự nhiên. */
function doiXungHo(text, xh) {
  if (!xh || xh === "mình") return text;
  return text.replace(/(^|[^\p{L}])([Mm])ình(?![\p{L}])/gu,
    (_, truoc, m) => truoc + (m === "M" ? xh[0].toUpperCase() + xh.slice(1) : xh));
}
function soanTin(nt, goc) {
  let t = doiXungHo((goc || "").trim(), nt.xung_ho);
  const ten = (nt.ten_goi || "").trim();
  if (ten && !t.toLowerCase().startsWith(ten.toLowerCase())) t = `${ten} ơi, ` + t.charAt(0).toLowerCase() + t.slice(1);
  return t;
}
function tinChoNguoiThan(cb) {
  const kq = cb.ket_qua;
  let t = (kq.tom_tat_cho_nguoi_than || "").trim();
  if (t) {
    // Tin cho người thân luôn phải kết bằng lời nhờ liên lạc lại; AI đôi khi quên.
    if (!/gọi|liên lạc|đến chỗ|qua chỗ/i.test(t)) t = t.replace(/[.!…\s]*$/, ".") + " Gọi cho mình ngay nhé.";
    return t;
  }
  return `Có người đang nhắn tin cho mình, có dấu hiệu lừa đảo${cb.ten_the ? ` (giống chiêu "${cb.ten_the}")` : ""}. Gọi cho mình một chút nhé.`;
}

/* Chép đồng bộ ngay trong lúc bấm: Safari chặn nếu chép sau khi trang đã mở app/tab khác. */
function saoChep(text) {
  let ok = false;
  const t = el("textarea"); t.value = text; t.setAttribute("readonly", "");
  t.style.cssText = "position:fixed;top:0;left:0;opacity:0";
  document.body.append(t); t.select();
  try { ok = document.execCommand("copy"); } catch { ok = false; }
  t.remove();
  if (!ok && navigator.clipboard) navigator.clipboard.writeText(text).catch(() => {});
}

/* Ghi nhớ trên máy: đã báo ai, bằng cách nào, trong cuộc trò chuyện này. */
function khoaDaBao() { return `cham_da_bao_${S.toi.id}_${S.htId}`; }
function daBaoDs() {
  if (!S.htId) return [];
  try { return JSON.parse(localStorage.getItem(khoaDaBao())) || []; } catch { return []; }
}
function ghiDaBao(nt, cach) {
  if (!S.htId) return;
  const ds = daBaoDs().filter((x) => x.so !== nt.so_dien_thoai);
  ds.push({ ten: nt.ten_goi, so: nt.so_dien_thoai, cach, luc: Date.now() });
  localStorage.setItem(khoaDaBao(), JSON.stringify(ds));
  if (S.canhBao) veCanhBao(S.canhBao);
}

/* Một nút liên lạc. Gọi, SMS, Zalo là thẻ <a> thật để điện thoại mở đúng app. */
function nutLienLac(nt, kenh, layTin, { cls = "", nhan, laThu = false, icon } = {}) {
  const ten = nt ? nt.ten_goi : "";
  const xong = (cach) => { if (nt && !laThu) ghiDaBao(nt, cach); dongNgan("#hop-thoai"); };
  const theA = (text, href) => {
    const a = el("a", "nut " + cls); a.href = href;
    if (icon) a.innerHTML = icon;
    a.append(text); return a;
  };
  if (kenh === "goi") {
    const a = theA(nhan || `Gọi ${ten}`, "tel:" + nt.so_dien_thoai);
    a.addEventListener("click", () => xong("gọi điện"));
    return a;
  }
  if (kenh === "sms") {
    const a = theA(nhan || "Mở app Tin nhắn", "#");
    const capNhat = () => { a.href = `sms:${nt.so_dien_thoai}?&body=${encodeURIComponent(layTin())}`; };
    capNhat();
    a.addEventListener("click", () => { capNhat(); xong("SMS"); });
    return a;
  }
  if (kenh === "zalo") {
    const a = theA(nhan || "Sao chép tin và mở Zalo", "https://zalo.me/" + nt.so_dien_thoai);
    a.target = "_blank"; a.rel = "noopener";
    a.addEventListener("click", () => {
      saoChep(layTin());
      thongBao(`Đã sao chép tin. Dán vào khung chat Zalo với ${ten} rồi gửi nhé.`);
      xong("Zalo");
    });
    return a;
  }
  if (kenh === "messenger") {
    return nut(nhan || (CO_CHIA_SE ? "Mở bảng chia sẻ" : "Sao chép tin và mở Messenger"), cls, async () => {
      const t = layTin();
      if (CO_CHIA_SE) {
        try { await navigator.share({ text: t }); xong("Messenger"); }
        catch (e) {
          if (e.name !== "AbortError") { saoChep(t); thongBao("Không mở được bảng chia sẻ, đã sao chép tin để bạn dán."); }
        }
      } else {
        saoChep(t); window.open("https://www.messenger.com/", "_blank", "noopener");
        thongBao(`Đã sao chép tin. Mở cuộc trò chuyện với ${ten} trên Messenger rồi dán vào nhé.`);
        xong("Messenger");
      }
    });
  }
  if (kenh === "cham") {
    return nut(nhan || "Gửi trong Chạm", cls, async (e) => {
      e.currentTarget.disabled = true;
      const b = e.currentTarget;
      try {
        const r = await api("/api/hoi-thoai", { method: "POST", body: { so_dien_thoai: nt.so_dien_thoai } });
        await api(`/api/hoi-thoai/${r.id}/tin`, { method: "POST", body: { noi_dung: layTin() } });
        thongBao(`Đã nhắn cho ${ten} trong Chạm.`);
        xong("Chạm"); taiDs();
      } catch (err) { thongBao(err.message); b.disabled = false; }
    });
  }
  return nut(nhan || "Sao chép tin", cls, () => { saoChep(layTin()); thongBao("Đã sao chép tin."); });
}

const HUONG_DAN_KENH = {
  zalo: (t) => `Zalo không cho điền sẵn tin. Bấm nút dưới: tin được sao chép và Zalo mở khung chat với ${t}, bạn chỉ cần dán rồi gửi.`,
  messenger: (t) => CO_CHIA_SE
    ? `Bấm nút dưới, chọn Messenger trong bảng chia sẻ rồi chọn ${t}.`
    : `Tin sẽ được sao chép. Bạn mở cuộc trò chuyện với ${t} trên Messenger rồi dán vào.`,
  sms: (t) => LA_CAM_UNG
    ? `Mở app Tin nhắn với nội dung soạn sẵn gửi tới ${t}.`
    : "SMS chỉ gửi được trên điện thoại. Trên máy tính, bạn sao chép tin rồi gửi bằng cách khác.",
  cham: (t) => `${t} cũng dùng Chạm, tin sẽ gửi ngay trong app.`,
};

/* Xem trước, sửa được, rồi gửi qua kênh đã chọn. */
function moXemTruoc(nt, goc, kenh = nt.kenh, laThu = false) {
  if (kenh === "cham" && !nt.co_cham) kenh = "zalo";
  const than = hopThoai(`${laThu ? "Gửi thử cho" : "Nhắn cho"} ${nt.ten_goi} qua ${TEN_KENH[kenh]}`);
  than.append(el("p", null, HUONG_DAN_KENH[kenh](nt.ten_goi)));
  const o = el("textarea"); o.value = soanTin(nt, goc); o.maxLength = 2000; o.setAttribute("aria-label", "Nội dung tin");
  than.append(o);
  const hang = el("div", "hop-nut");
  hang.append(nut("Huỷ", "nhe", () => dongNgan("#hop-thoai")), nutLienLac(nt, "sao_chep", () => o.value));
  if (!(kenh === "sms" && !LA_CAM_UNG)) hang.append(nutLienLac(nt, kenh, () => o.value, { cls: "chinh", laThu }));
  than.append(hang);
}

/* Mọi cách liên lạc với từng người trong vòng tròn. */
function moCachKhac(goc) {
  const vt = S.toi.vong_tron;
  const than = hopThoai("Báo cho người thân");
  if (!vt.length) {
    than.append(el("p", null, "Bạn chưa có ai trong Vòng tròn tin cậy. Thêm một người để Lá chắn giúp bạn báo nhanh."));
  }
  for (const nt of vt) {
    const khoi = el("div", "lien-lac");
    khoi.append(el("b", null, nt.ten_goi), el("small", null, `${dinhDangSdt(nt.so_dien_thoai)} · hay dùng ${TEN_KENH[nt.kenh]}`));
    const hang = el("div", "hang-nut");
    if (LA_CAM_UNG) hang.append(nutLienLac(nt, "goi", null, { cls: "do", nhan: "Gọi", icon: IC.goi }));
    const kenhs = ["zalo", "messenger", ...(LA_CAM_UNG ? ["sms"] : []), ...(nt.co_cham ? ["cham"] : [])];
    for (const k of kenhs) hang.append(nut(TEN_KENH[k], k === nt.kenh ? "chinh" : "", () => moXemTruoc(nt, goc, k)));
    khoi.append(hang); than.append(khoi);
  }
  const cuoi = el("div", "hop-nut");
  if (vt.length < 3) cuoi.append(nut("Thêm người thân", vt.length ? "nhe" : "chinh", () => moFormNguoiThan(null, (nt) => moXemTruoc(nt, goc))));
  cuoi.append(nutLienLac(null, "sao_chep", () => goc), nut("Đóng", "nhe", () => dongNgan("#hop-thoai")));
  than.append(cuoi);
}

/* Khối trong bảng cảnh báo khi phát hiện bị cô lập. */
function nguoiChuaBao() {
  const da = daBaoDs();
  return S.toi.vong_tron.find((n) => !da.some((x) => x.so === n.so_dien_thoai)) || null;
}
function khoiNguoiThan(cb) {
  const goc = tinChoNguoiThan(cb);
  const vt = S.toi.vong_tron, da = daBaoDs();
  const cl = el("div", "dong-co-lap");
  const hang = el("div", "hang-nut");
  if (!vt.length) {
    cl.append(el("p", null, "Họ đang muốn bạn giữ bí mật. Đây chính là lúc nên báo cho người thân."));
    hang.append(nut("Thêm người thân (30 giây)", "chinh", () => moFormNguoiThan(null, (nt) => moXemTruoc(nt, goc))));
  } else {
    const chua = nguoiChuaBao();
    if (da.length) {
      const cuoi = da[da.length - 1];
      cl.append(el("p", "da-bao", `✓ Đã liên lạc ${da.map((x) => x.ten).join(", ")} (${cuoi.cach} lúc ${gio(cuoi.luc)}).`
        + (chua ? ` Báo thêm ${chua.ten_goi}?` : "")));
    } else {
      cl.append(el("p", null, `Họ đang muốn bạn giữ bí mật. Hãy báo cho ${vt[0].ten_goi} ngay.`));
    }
    if (chua) {
      if (LA_CAM_UNG) hang.append(nutLienLac(chua, "goi", null, { cls: "do", nhan: `Gọi ${chua.ten_goi}`, icon: IC.goi }));
      hang.append(nut(`Nhắn ${TEN_KENH[chua.kenh]} cho ${chua.ten_goi}`, "chinh", () => moXemTruoc(chua, goc)));
    }
    hang.append(nut("Cách khác", "", () => moCachKhac(goc)));
  }
  cl.append(hang);
  return cl;
}

/* Thêm hoặc sửa một người (idx = null là thêm mới). */
function moFormNguoiThan(idx, sauKhiLuu) {
  const cu = idx != null ? S.toi.vong_tron[idx] : null;
  const than = hopThoai(cu ? `Sửa: ${cu.ten_goi}` : "Thêm người thân tin cậy");
  const f = el("div", "form-nt");
  const nhan = (chu, ...con) => { const l = el("label"); l.append(el("span", null, chu), ...con); return l; };

  const oTen = el("input"); oTen.placeholder = "vd. Mẹ, Bố, Anh Hai"; oTen.maxLength = 30; oTen.value = cu ? cu.ten_goi : "";
  const oSo = el("input"); oSo.type = "tel"; oSo.inputMode = "tel"; oSo.autocomplete = "off";
  oSo.placeholder = "vd. 0901 234 567"; oSo.value = cu ? dinhDangSdt(cu.so_dien_thoai) : "";
  const hangSo = el("div", "hang-so"); hangSo.append(oSo);
  if (CO_DANH_BA) hangSo.append(nut("Danh bạ", "", async () => {
    try {
      const [c] = await navigator.contacts.select(["name", "tel"], { multiple: false });
      if (!c) return;
      if (c.tel && c.tel[0]) oSo.value = c.tel[0];
      if (!oTen.value && c.name && c.name[0]) oTen.value = c.name[0];
      capNhat();
    } catch { /* người dùng huỷ */ }
  }));

  const kenhBox = el("fieldset", "chon-kenh");
  kenhBox.append(el("legend", null, "Người này hay dùng"));
  for (const k of ["zalo", "messenger", "sms", "cham"]) {
    const l = el("label", "radio"); const r = el("input"); r.type = "radio"; r.name = "kenh-nt"; r.value = k;
    r.checked = (cu ? cu.kenh : "zalo") === k;
    l.append(r, TEN_KENH[k]); kenhBox.append(l);
  }
  const chonXh = el("select");
  for (const x of XUNG_HO) { const op = el("option", null, x); op.value = x; chonXh.append(op); }
  chonXh.value = cu ? cu.xung_ho : "mình";

  const xemTruoc = el("div", "xem-truoc");
  const capNhat = () => {
    xemTruoc.replaceChildren(el("small", null, "Xem trước tin Lá chắn soạn sẵn:"),
      el("p", null, soanTin({ ten_goi: oTen.value.trim() || "…", xung_ho: chonXh.value }, TIN_MAU)));
  };
  oTen.addEventListener("input", capNhat); chonXh.addEventListener("change", capNhat);
  capNhat();

  const loi = el("p", "loi");
  f.append(nhan("Tên gọi", oTen), nhan("Số điện thoại", hangSo), kenhBox, nhan("Bạn xưng là", chonXh), xemTruoc, loi);
  f.append(el("p", "ghi-chu", "Số của người thân chỉ dùng để mở nút gọi, nhắn tin. Không bao giờ gửi cho AI."));
  than.append(f);

  const ds = () => S.toi.vong_tron.map((n) => ({ ten_goi: n.ten_goi, so_dien_thoai: n.so_dien_thoai, kenh: n.kenh, xung_ho: n.xung_ho }));
  const luuDs = async (moi, thongDiep) => {
    try {
      S.toi = await api("/api/vong-tron", { method: "PUT", body: { ds: moi } });
      dongNgan("#hop-thoai"); thongBao(thongDiep);
      if (!$("#ngan-cai-dat").hidden) veCaiDat();
      if (S.canhBao) veCanhBao(S.canhBao);
      return true;
    } catch (e) { loi.textContent = e.message; return false; }
  };
  const hang = el("div", "hop-nut");
  if (cu) hang.append(nut("Xoá", "nhe", () => { const m = ds(); m.splice(idx, 1); luuDs(m, `Đã xoá ${cu.ten_goi} khỏi vòng tròn.`); }));
  hang.append(nut("Huỷ", "nhe", () => dongNgan("#hop-thoai")), nut("Lưu", "chinh", async () => {
    const moi = { ten_goi: oTen.value.trim(), so_dien_thoai: oSo.value.trim(),
      kenh: kenhBox.querySelector("input:checked").value, xung_ho: chonXh.value };
    if (!moi.ten_goi) { loi.textContent = "Cần điền tên gọi."; return; }
    const m = ds(); if (cu) m[idx] = moi; else m.push(moi);
    const vt = cu ? idx : m.length - 1;
    if (await luuDs(m, `Đã lưu ${moi.ten_goi} vào Vòng tròn tin cậy.`) && sauKhiLuu) sauKhiLuu(S.toi.vong_tron[vt]);
  }));
  than.append(hang);
  if (!LA_CAM_UNG) setTimeout(() => oTen.focus(), 50);
}

function veCaiDat() {
  const than = $("#cd-noi-dung"); than.replaceChildren();
  const hs = el("div", "ho-so");
  const t = el("div", "ho-so-ten");
  if (laKhach()) t.append(el("b", null, "Khách (dùng thử)"), el("small", null, "Tự xoá sau 24 giờ"));
  else t.append(el("b", null, S.toi.ten_hien_thi), el("small", null, dinhDangSdt(S.toi.so_dien_thoai)));
  hs.append(avatar(el("span", "anh-dai-dien lon"), S.toi.ten_hien_thi, "u" + S.toi.id), t);
  if (!laKhach()) hs.append(nut("Sửa tên", "nho", moDoiTen));
  than.append(hs);
  if (laKhach()) {
    const k = el("div", "khach-nhac");
    k.append(el("p", null, "Bạn đang dùng thử: các tin nhắn tới là tài khoản mẫu (bot) đóng vai kẻ lừa đảo. Tạo tài khoản để kết bạn và nhắn tin với bạn bè."),
      nut("Tạo tài khoản", "nho chinh", () => thoatKhach(true)));
    than.append(k);
  }

  const d1 = el("div", "cai-dat-dong");
  const c1 = el("div");
  c1.append(el("b", null, "Lá chắn chống lừa đảo"),
    el("p", null, S.toi.la_chan.bat
      ? `Đang bật từ ${new Date(S.toi.la_chan.dong_y_luc).toLocaleString("vi-VN")}. Tắt đi cũng là rút lại đồng ý.`
      : "Tự nhận ra dấu hiệu lừa đảo trong tin nhắn bạn nhận. Chỉ bạn thấy cảnh báo."));
  const sw = el("button", "cong-tac"); sw.type = "button"; sw.setAttribute("role", "switch");
  sw.setAttribute("aria-checked", String(S.toi.la_chan.bat)); sw.setAttribute("aria-label", "Lá chắn chống lừa đảo");
  sw.addEventListener("click", async () => {
    if (!S.toi.la_chan.bat) { moiBatLaChan(veCaiDat); return; }
    try {
      S.toi = await api("/api/la-chan", { method: "POST", body: { bat: false } });
      veToi(); veCaiDat(); thongBao("Đã tắt Lá chắn và rút lại đồng ý.");
      if (S.htId) { S.canhBao = null; S.cb = 0; veTin(); veCanhBao(null); veChip(); taiChat(); }
      taiDs();
    } catch (e) { thongBao(e.message); }
  });
  d1.append(c1, sw);

  const d2 = el("div", "cai-dat-khoi");
  d2.append(el("b", null, "Vòng tròn tin cậy"), el("p", null,
    "Khi có người đòi bạn giữ bí mật hay ép chuyển tiền, Lá chắn nhắc bạn liên lạc ngay với những người này (tối đa 3, người đầu tiên được ưu tiên). Họ không nhận được gì cho tới khi chính bạn bấm gửi."));
  const ol = el("ol", "ds-nt");
  S.toi.vong_tron.forEach((nt, i) => {
    const li = el("li"), tt = el("div");
    tt.append(el("b", null, nt.ten_goi), el("small", null, `${dinhDangSdt(nt.so_dien_thoai)} · ${TEN_KENH[nt.kenh]}`));
    li.append(tt, nut("Gửi thử", "", () => moXemTruoc(nt, TIN_THU, nt.kenh, true)), nut("Sửa", "", () => moFormNguoiThan(i)));
    ol.append(li);
  });
  if (S.toi.vong_tron.length) d2.append(ol);
  if (S.toi.vong_tron.length < 3) d2.append(nut("+ Thêm người", "", () => moFormNguoiThan(null)));

  const d3 = el("div", "cai-dat-dong");
  const c3 = el("div");
  c3.append(el("b", null, "Quyền riêng tư"), el("p", null,
    "Tin nhắn lưu trên máy chủ để hai bên trò chuyện được và tự xoá sau 7 ngày. Khi Lá chắn bật, số điện thoại, số tài khoản, CCCD, email được che trước khi gửi AI (Google Gemini) phân tích. Số của người thân chỉ dùng để mở nút gọi, nhắn tin và không bao giờ gửi cho AI. Không ai khác thấy cảnh báo của bạn."));
  d3.append(c3);

  if (laKhach()) { than.append(d1, d2, d3, nut("Thoát dùng thử", "rong", () => thoatKhach(false))); return; }
  const tk = el("div", "cai-dat-khoi");
  const hang = el("div", "hang-nut");
  hang.append(nut("Đổi mật khẩu", "nho", moDoiMatKhau), nut("Xoá tài khoản", "nho nguy", moXoaTaiKhoan));
  tk.append(el("b", null, "Tài khoản"), el("p", null, `Tham gia Chạm ${truoc(S.toi.tao_luc)}.`), hang);
  than.append(d1, d2, d3, tk, nut("Đăng xuất", "rong", async () => {
    try { await api("/api/dang-xuat", { method: "POST" }); } catch { /* vẫn thoát */ }
    location.reload();
  }));
}
for (const id of ["#nut-cai-dat", "#nut-cai-dat-2"]) $(id).addEventListener("click", () => { veCaiDat(); moNgan("#ngan-cai-dat"); });

/* ───────── gửi tin ───────── */
function tuGian() {
  const o = $("#o-soan"); o.style.height = "auto"; o.style.height = Math.min(o.scrollHeight, 140) + "px";
}
$("#o-soan").addEventListener("input", tuGian);
// Điện thoại: bấm vào ô nhắn thì thu gọn cảnh báo, nhường chỗ cho bàn phím và đoạn chat.
$("#o-soan").addEventListener("focus", () => { if (matchMedia("(max-width:760px)").matches) thuGonCanhBao(); });
$("#o-soan").addEventListener("keydown", (e) => {
  if (e.key === "Enter" && !e.shiftKey && !e.isComposing && !LA_CAM_UNG) { e.preventDefault(); $("#form-gui").requestSubmit(); }
});
$("#form-gui").addEventListener("submit", async (e) => {
  e.preventDefault();
  const o = $("#o-soan"), nd = o.value.trim();
  if (!nd || !S.htId) return;
  const the = S.the, id = S.htId;
  o.value = ""; tuGian(); if (LA_CAM_UNG) o.focus();
  const tam = { id: "tam" + Date.now(), cua_toi: true, noi_dung: nd, tao_luc: Date.now(), cho: true };
  S.cho.push(tam); veTin(true);
  try {
    const r = await api(`/api/hoi-thoai/${id}/tin`, { method: "POST", body: { noi_dung: nd } });
    tam.realId = r.id;
    if (the === S.the) { await taiChat(); veTin(true); }
    taiDs();
  } catch (err) {
    S.cho = S.cho.filter((c) => c !== tam);
    if (the === S.the) { veTin(); if (!o.value) o.value = nd; }
    thongBao(err.message);
  }
});

/* ───────── khởi động ───────── */
(async () => {
  try { S.toi = await api("/api/toi"); } catch { S.toi = null; }
  if (S.toi) vaoUngDung(false); else veManDangNhap();
})();
