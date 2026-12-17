// Isyara web: kamera -> MediaPipe (pembaca tangan) -> fitur -> model kNN -> penyaring -> subtitle + suara.
// Alurnya sama dengan scripts/jalankan.py, hanya dalam JavaScript dan berjalan di browser pengguna.
// Mode uji tanpa kamera: index.html?tiruan=<folder berisi daftar.json + gambar PNG>.

// MediaPipe Tasks Vision 0.10.14 disimpan di vendor/ (disalin dari CDN jsdelivr + model tangan Google,
// dicek SHA-256 08-12-2026). Website hanya bergantung pada host-nya sendiri, dan tetap jalan tanpa internet
// kalau dibuka dari laptop (http://localhost). Demo di depan juri tidak boleh bergantung pada CDN luar.
import { FilesetResolver, HandLandmarker, DrawingUtils } from "../vendor/mediapipe/vision_bundle.mjs";
import { bentukTangan, sisiPython } from "./fitur.js";
import { Model } from "./model.js";
import { PemantauGerak, Penyaring, Perangkai } from "./penyaring.js";
import * as suara from "./suara.js";

// Kode versi paket (?v=... ditempel scripts/bikin_web.py ke alamat app.js). Dipakai juga untuk file data,
// supaya browser tidak mencampur file versi lama dari cache dengan versi baru (T44). Kosong saat pengembangan.
export const VERSI_URL = new URL(import.meta.url).search;
const MEDIAPIPE_WASM = new URL("../vendor/mediapipe/wasm", import.meta.url).href;
const MODEL_TANGAN = new URL("../vendor/mediapipe/hand_landmarker.task", import.meta.url).href;

const $ = (id) => document.getElementById(id);
const kanvas = $("kanvas");
const ctx = kanvas.getContext("2d", { willReadFrequently: false });
const params = new URLSearchParams(location.search);

const keadaan = {
  sistem: "sibi", pengaturan: null, model: {}, detektor: {}, berkasMediapipe: null,
  penyaring: null, perangkai: null, suaraNyala: true, contekan: false, fps: 0, waktuLalu: 0,
  putaran: 0, kameraMati: false, gagal: 0,
  deteksi: true, // tombol Deteksi (D): false = kamera tetap menyala, MediaPipe & model tidak dijalankan
  arah: "user", // kamera depan ("user") atau belakang ("environment")
  sumber: null, tiruan: null, pesanSampai: 0, jalan: false,
};
window.isyara = keadaan; // untuk uji otomatis & debugging dari console

// ---------- muat model ----------
async function muatSemua() {
  const ambil = async (url) => { const r = await fetch(url); if (!r.ok) throw new Error(`${url}: ${r.status}`); return r.json(); };
  keadaan.pengaturan = await ambil(`model/aturan.json${VERSI_URL}`);
  await suara.muat().catch((e) => console.warn("Suara tidak termuat, subtitle tetap jalan", e));
  for (const s of keadaan.pengaturan.sistem) keadaan.model[s] = new Model(await ambil(`model/${s}.json${VERSI_URL}`));
  document.querySelectorAll(".mode button").forEach((b) => { b.disabled = !keadaan.model[b.dataset.sistem]; });
  keadaan.berkasMediapipe = await FilesetResolver.forVisionTasks(MEDIAPIPE_WASM);
  await detektor(keadaan.sistem);
  aturPerangkai();
}

// Yang disimpan adalah JANJI (promise), bukan hasilnya: kalau ganti mode dan loop kamera meminta detektor
// bersamaan, keduanya menunggu detektor yang sama, jadi model tangan tidak dimuat dua kali (T50).
function detektor(sistem) {
  keadaan.detektor[sistem] ??= buatDetektor(sistem).catch((e) => {
    delete keadaan.detektor[sistem]; // gagal: permintaan berikutnya boleh mencoba lagi
    throw e;
  });
  return keadaan.detektor[sistem];
}

async function buatDetektor(sistem) {
  const opsi = (delegate) => ({
    baseOptions: { modelAssetPath: MODEL_TANGAN, delegate },
    runningMode: "VIDEO",
    numHands: keadaan.pengaturan.MAKS_TANGAN[sistem],
    minHandDetectionConfidence: keadaan.pengaturan.CONFIDENCE_DETEKSI,
  });
  try {
    return await HandLandmarker.createFromOptions(keadaan.berkasMediapipe, opsi("GPU"));
  } catch {
    return await HandLandmarker.createFromOptions(keadaan.berkasMediapipe, opsi("CPU"));
  }
}

// Detektor yang rusak (mis. kartu grafis direset Windows) dibuang; frame berikutnya membuat yang baru.
async function buangDetektor(sistem) {
  const lama = keadaan.detektor[sistem];
  delete keadaan.detektor[sistem];
  try { (await lama)?.close(); } catch { /* memang sudah rusak */ }
}

function aturPerangkai() {
  const p = keadaan.pengaturan;
  keadaan.penyaring = new Penyaring(p.JENDELA_SMOOTHING, p.AMBANG_CONFIDENCE);
  keadaan.pemantau = new PemantauGerak(keadaan.model[keadaan.sistem].batasGerak, p.GERAK_JEDA_FRAME);
  const lama = keadaan.perangkai;
  keadaan.perangkai = new Perangkai({
    teksKata: keadaan.model[keadaan.sistem].teksKata, labelSpasi: p.LABEL_SPASI, labelHapus: p.LABEL_HAPUS,
    hapusTunda: p.HAPUS_ULANG_TUNDA, hapusJeda: p.HAPUS_ULANG_JEDA,
  });
  if (lama) keadaan.perangkai.potongan = lama.potongan; // ganti mode: subtitle tetap
}

// ---------- sumber gambar: kamera atau tiruan ----------
const mintaKamera = (facingMode) => navigator.mediaDevices.getUserMedia({
  video: { facingMode, width: { ideal: 1280 }, height: { ideal: 720 } }, audio: false,
});

async function bukaKamera() {
  const video = document.createElement("video");
  video.playsInline = true; video.muted = true;
  try {
    // "exact": tanpa ini browser diam-diam memberi kamera depan kalau kamera belakang tidak ada.
    video.srcObject = await mintaKamera(keadaan.arah === "environment" ? { exact: "environment" } : "user");
  } catch (e) {
    if (keadaan.arah === "user" || e.name === "NotAllowedError") throw e;
    console.warn("Kamera belakang tidak bisa dibuka, kembali ke kamera depan", e);
    keadaan.arah = "user";
    video.srcObject = await mintaKamera("user");
  }
  // Kamera dicabut / diambil aplikasi lain: jangan diam dengan gambar beku (T49).
  // (Kejadian "ended" tidak muncul kalau Isyara sendiri yang mematikan kamera.)
  for (const t of video.srcObject.getVideoTracks()) {
    t.addEventListener("ended", () => { if (keadaan.sumber?.gambar === video && keadaan.jalan) matikanKamera("Kamera terputus. Tekan K untuk menyalakan lagi"); });
  }
  await video.play();
  // Gambar untuk pembaca tangan SELALU dicerminkan (model dilatih begitu, BISINDO bergantung kiri-kanan).
  // Kamera belakang: kanvasnya dibalik lagi lewat CSS, jadi yang TERLIHAT normal seperti kamera HP biasa.
  kanvas.classList.toggle("balik", keadaan.arah === "environment");
  return { gambar: video, lebar: () => video.videoWidth, tinggi: () => video.videoHeight, cermin: true };
}

async function bukaTiruan(folder) {
  if (new URL(folder, location.href).origin !== location.origin) throw new Error("gambar uji harus dari alamat yang sama");
  // Gambar uji sudah dicerminkan saat direkam (seperti kamera.baca_frame), jadi tidak dicerminkan lagi.
  const daftar = await (await fetch(`${folder}/daftar.json`)).json();
  const gambar = await Promise.all(daftar.gambar.map((nama) => new Promise((ok, gagal) => {
    const g = new Image(); g.onload = () => ok(g); g.onerror = gagal; g.src = `${folder}/${nama}`;
  })));
  keadaan.tiruan = { gambar, i: 0, selesai: false };
  const sumber = { gambar: gambar[0], lebar: () => sumber.gambar.naturalWidth, tinggi: () => sumber.gambar.naturalHeight, cermin: false };
  return sumber;
}

// ---------- loop utama ----------
function gambarFrame(sumber) {
  const L = sumber.lebar(), T = sumber.tinggi();
  if (!L || !T) return false;
  if (kanvas.width !== L || kanvas.height !== T) { kanvas.width = L; kanvas.height = T; }
  ctx.save();
  if (sumber.cermin) { ctx.translate(L, 0); ctx.scale(-1, 1); } // seperti cermin, sama dengan kamera.baca_frame
  ctx.drawImage(sumber.gambar, 0, 0, L, T);
  ctx.restore();
  return true;
}

function tanganTerbaca(hasil, sistem) {
  // Sama dengan fitur.tangan_terbaca: lebih banyak tangan dari batas -> BISINDO lewati frame (T20).
  const titik = (hasil.landmarks || []).map((t) => t.map((p) => [p.x, p.y, p.z]));
  const sisi = (hasil.handedness || []).map((h) => sisiPython(h[0].categoryName)); // label JS terbalik (T43)
  const maks = keadaan.pengaturan.MAKS_TANGAN[sistem];
  if (titik.length > maks && maks > 1) return [[], []];
  return [titik.slice(0, maks), sisi.slice(0, maks)];
}

let waktuDeteksi = 0;
// putaran: nomor loop yang sah. Setiap kamera dinyalakan, nomor naik; loop lama yang masih berjalan
// (mis. menunggu MediaPipe) berhenti sendiri, jadi tidak pernah ada dua loop sekaligus.
function mulaiLoop() {
  const g = ++keadaan.putaran;
  requestAnimationFrame(() => langkah(g));
}

// Satu frame yang gagal tidak boleh menghentikan aplikasi (T49): frame itu dilewati. Gagal 10x berturut-turut:
// pembaca tangan dibuat ulang. Gagal 30x: kamera dimatikan dengan pesan, bukan membeku diam-diam.
const GAGAL_BUAT_ULANG = 10, GAGAL_BERHENTI = 30;
async function langkah(g = keadaan.putaran) {
  if (!keadaan.jalan || g !== keadaan.putaran) return;
  const { sistem } = keadaan;
  try {
    await prosesFrame(g);
    if (g === keadaan.putaran) keadaan.gagal = 0;
  } catch (e) {
    if (!keadaan.jalan || g !== keadaan.putaran) return;
    keadaan.gagal += 1;
    console.error(`Frame gagal (${keadaan.gagal}x berturut-turut)`, e);
    if (keadaan.gagal >= GAGAL_BERHENTI) { matikanKamera("Pembaca tangan bermasalah. Tekan K untuk mencoba lagi"); return; }
    if (keadaan.gagal % GAGAL_BUAT_ULANG === 0) await buangDetektor(sistem);
  }
  if (!keadaan.jalan || g !== keadaan.putaran) return;
  if (keadaan.tiruan?.selesai) { keadaan.jalan = false; document.body.dataset.tiruanSelesai = "1"; return; }
  requestAnimationFrame(() => langkah(g));
}

async function prosesFrame(g) {
  const { sumber, sistem } = keadaan;
  if (keadaan.tiruan) {
    const t = keadaan.tiruan;
    sumber.gambar = t.gambar[Math.min(t.i, t.gambar.length - 1)];
    t.i += 1;
    t.selesai = t.i >= t.gambar.length;
  }
  const adaGambar = gambarFrame(sumber);
  if (adaGambar && !keadaan.deteksi) {
    // Deteksi mati: video tetap tampil, MediaPipe (pembaca tangan) dan model tidak dijalankan sama sekali.
    const sekarang = performance.now();
    if (keadaan.waktuLalu) keadaan.fps = 0.9 * keadaan.fps + 0.1 * (1000 / Math.max(sekarang - keadaan.waktuLalu, 1));
    keadaan.waktuLalu = sekarang;
    tampilkan(null, 0);
  } else if (adaGambar) {
    const det = await detektor(sistem);
    if (!keadaan.jalan || g !== keadaan.putaran) return; // kamera dimatikan saat menunggu: jangan menggambar lagi
    waktuDeteksi = Math.max(waktuDeteksi + 1, performance.now());
    const hasil = det.detectForVideo(kanvas, waktuDeteksi);
    if (hasil.landmarks?.length) {
      const alat = new DrawingUtils(ctx);
      for (const t of hasil.landmarks) {
        alat.drawConnectors(t, HandLandmarker.HAND_CONNECTIONS, { color: "#2dd4bf", lineWidth: 3 });
        alat.drawLandmarks(t, { color: "#f0f6fc", lineWidth: 1, radius: 3 });
      }
    }
    let label = null, yakin = 0, status = "";
    const [tangan, sisi] = tanganTerbaca(hasil, sistem);
    const model = keadaan.model[sistem];
    const rasio = kanvas.height / kanvas.width;
    // Sama dengan jalankan.py (T37): frame dihitung hanya kalau tangan DIAM.
    const diam = keadaan.pemantau.tambah(tangan.length ? bentukTangan(tangan, rasio, keadaan.pengaturan.RASIO_DATA_LAMA) : []);
    if (tangan.length) {
      ({ label, yakin } = model.tebak(tangan, rasio, sisi, keadaan.pengaturan.RASIO_DATA_LAMA));
      const isKata = !/^[A-Z]$/.test(label) && label !== keadaan.pengaturan.LABEL_SPASI && label !== keadaan.pengaturan.LABEL_HAPUS;
      if (isKata && !(label in model.teksKata)) { label = null; yakin = 0; }
      else if (!diam) status = "gerak";
    }
    const stabil = keadaan.penyaring.tambah(label, status ? 0 : yakin);
    const kejadian = keadaan.perangkai.tambah(stabil);
    if (keadaan.suaraNyala) suara.bunyikan(kejadian);
    const sekarang = performance.now();
    if (keadaan.waktuLalu) keadaan.fps = 0.9 * keadaan.fps + 0.1 * (1000 / Math.max(sekarang - keadaan.waktuLalu, 1));
    keadaan.waktuLalu = sekarang;
    tampilkan(label === null ? null : (model.teksKata[label] || label), yakin, status);
  }
}

// ---------- tampilan ----------
let subtitleLama = null;
function tampilkan(label, yakin, status = "") {
  const baca = $("baca");
  if (keadaan.kameraMati) { baca.textContent = "Kamera mati · tekan K untuk menyalakan"; baca.classList.remove("yakin"); }
  else if (!keadaan.deteksi) { baca.textContent = "Deteksi tangan mati · tekan D untuk menyalakan"; baca.classList.remove("yakin"); }
  else if (label === null) { baca.textContent = "Tunjukkan tangan ke kamera"; baca.classList.remove("yakin"); }
  else {
    baca.innerHTML = "";
    const b = document.createElement("b"); b.textContent = label;
    const ket = status === "gerak" ? "tahan diam…" : `${Math.round(yakin * 100)}%`;
    baca.append(b, ket);
    baca.classList.toggle("yakin", !status && yakin >= keadaan.pengaturan.AMBANG_CONFIDENCE);
  }
  $("fps").textContent = `${Math.round(keadaan.fps)} fps`;
  if (performance.now() > keadaan.pesanSampai) $("pesan").hidden = true;
  const teks = keadaan.perangkai.teks;
  if (teks !== subtitleLama) {
    subtitleLama = teks;
    const sub = $("subtitle");
    sub.innerHTML = "";
    if (teks) {
      const s = document.createElement("span"); s.textContent = teks;
      const k = document.createElement("span"); k.className = "kursor";
      s.append(k); sub.append(s);
    } else {
      sub.innerHTML = '<span class="kosong">Subtitle muncul di sini. Bentuk huruf dan tahan ±½ detik.</span>';
    }
    sub.dataset.teks = teks;
  }
}

function pesan(teks, lama = 2000) {
  const p = $("pesan"); p.textContent = teks; p.hidden = false;
  keadaan.pesanSampai = performance.now() + lama;
}

function aturContekan() {
  const ada = keadaan.contekan;
  $("contekan").hidden = !ada;
  $("tata").classList.toggle("dengan-contekan", ada);
  document.querySelectorAll('[data-aksi="contekan"].tombol').forEach((b) => b.setAttribute("aria-pressed", String(ada)));
  $("contekan-judul").textContent = `Contekan ${keadaan.sistem.toUpperCase()}`;
  const img = $("contekan-gambar");
  img.hidden = false; $("contekan-kosong").hidden = true;
  img.onerror = () => { img.hidden = true; $("contekan-kosong").hidden = false; };
  const src = `contekan/${keadaan.sistem}.png${VERSI_URL}`;
  if (!img.src.endsWith(src)) img.src = src;
  img.alt = `Gambar abjad ${keadaan.sistem.toUpperCase()}`;
}

async function gantiSistem(sistem) {
  if (!keadaan.model[sistem] || sistem === keadaan.sistem) return;
  keadaan.sistem = sistem;
  document.querySelectorAll(".mode button").forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.sistem === sistem)));
  aturPerangkai(); // riwayat tebakan dikosongkan, subtitle tetap
  keadaan.perangkai.terakhir = null;
  aturContekan();
  if (!keadaan.contekan) $("contekan").hidden = true;
  pesan(`Mode: ${sistem.toUpperCase()}`);
  await detektor(sistem);
}

function aksi(nama) {
  if (nama === "kamera") { tombolKamera(); return; } // boleh sebelum kamera pernah dinyalakan
  if (nama === "balik") { balikKamera(); return; }
  if (nama === "deteksi") { tombolDeteksi(); return; } // boleh kapan saja, juga saat kamera mati
  const p = keadaan.perangkai;
  if (!p) return;
  if (nama === "spasi") { const k = p.spasi(); if (keadaan.suaraNyala) suara.bunyikan(k); }
  else if (nama === "hapus") p.hapus();
  else if (nama === "bersihkan") p.bersihkan();
  else if (nama === "suara") {
    keadaan.suaraNyala = !keadaan.suaraNyala;
    const b = document.querySelector('[data-aksi="suara"]');
    b.setAttribute("aria-pressed", String(keadaan.suaraNyala));
    b.querySelector("use").setAttribute("href", keadaan.suaraNyala ? "#i-suara" : "#i-bisu");
    b.querySelector("span").textContent = keadaan.suaraNyala ? "Suara" : "Bisu";
    if (!keadaan.suaraNyala) suara.hentikan();
    pesan(keadaan.suaraNyala ? "Suara nyala" : "Suara mati");
  } else if (nama === "contekan") { keadaan.contekan = !keadaan.contekan; $("contekan").classList.remove("besar"); aturContekan(); }
  else if (nama === "layar") {
    if (document.fullscreenElement) document.exitFullscreen?.();
    else document.documentElement.requestFullscreen?.().catch(() => pesan("Layar penuh tidak didukung browser ini"));
  }
  if (keadaan.jalan || keadaan.kameraMati) tampilkan(null, 0);
}

// ---------- tombol Kamera (K): mati = webcam benar-benar dilepas (lampu kamera padam), subtitle tetap ----------
function aturTombolKamera(nyala) {
  const b = document.querySelector('[data-aksi="kamera"]');
  b.setAttribute("aria-pressed", String(nyala));
  b.querySelector("use").setAttribute("href", nyala ? "#i-video" : "#i-video-mati");
  b.querySelector("span").textContent = nyala ? "Kamera" : "Kamera mati";
}

function matikanKamera(teksPesan, lama = 8000) {
  keadaan.jalan = false;
  keadaan.kameraMati = true;
  keadaan.gagal = 0;
  keadaan.sumber.gambar.srcObject?.getTracks().forEach((t) => t.stop());
  ctx.fillStyle = "#000"; ctx.fillRect(0, 0, kanvas.width, kanvas.height);
  keadaan.fps = 0; keadaan.waktuLalu = 0;
  aturPerangkai(); keadaan.perangkai.terakhir = null; // riwayat tebakan dikosongkan, subtitle tetap
  aturTombolKamera(false);
  pesan(teksPesan, lama);
  tampilkan(null, 0);
  setTimeout(() => { if (keadaan.kameraMati && performance.now() >= keadaan.pesanSampai) $("pesan").hidden = true; }, lama + 50);
}

// ---------- tombol Deteksi (D): kamera TETAP menyala, hanya pembacaan tangan yang berhenti ----------
function tombolDeteksi() {
  keadaan.deteksi = !keadaan.deteksi;
  const b = document.querySelector('[data-aksi="deteksi"]');
  b.setAttribute("aria-pressed", String(keadaan.deteksi));
  b.querySelector("use").setAttribute("href", keadaan.deteksi ? "#i-tangan" : "#i-tangan-mati");
  b.querySelector("span").textContent = keadaan.deteksi ? "Deteksi" : "Deteksi mati";
  if (keadaan.perangkai) { aturPerangkai(); keadaan.perangkai.terakhir = null; } // riwayat dikosongkan, subtitle tetap
  pesan(keadaan.deteksi ? "Deteksi tangan menyala" : "Deteksi tangan dimatikan");
  if (keadaan.perangkai) tampilkan(null, 0);
}

let sedangGantiKamera = false;
async function tombolKamera() {
  if (sedangGantiKamera) return;
  if (!keadaan.sumber) { $("tombol-mulai").click(); return; } // belum pernah mulai: sama dengan "Mulai kamera"
  sedangGantiKamera = true;
  try {
    if (keadaan.jalan) {
      matikanKamera("Kamera dimatikan", 2000);
    } else {
      if (!keadaan.tiruan) keadaan.sumber = await bukaKamera();
      keadaan.kameraMati = false;
      keadaan.jalan = true;
      aturTombolKamera(true);
      pesan("Kamera menyala");
      mulaiLoop();
    }
  } catch (e) {
    console.error(e);
    pesan(e.name === "NotAllowedError" ? "Izin kamera ditolak" : "Kamera tidak bisa dibuka");
  } finally {
    sedangGantiKamera = false;
  }
}

// ---------- tombol Balik (HP/tablet): kamera depan <-> belakang, subtitle tetap ----------
async function balikKamera() {
  if (sedangGantiKamera || keadaan.tiruan) return;
  const tujuan = keadaan.arah === "user" ? "environment" : "user";
  keadaan.arah = tujuan;
  if (!keadaan.sumber) { $("tombol-mulai").click(); return; } // belum pernah mulai: langsung buka kamera itu
  sedangGantiKamera = true;
  try {
    keadaan.jalan = false;
    keadaan.sumber.gambar.srcObject?.getTracks().forEach((t) => t.stop()); // Android: kamera lama harus dilepas dulu
    ctx.fillStyle = "#000"; ctx.fillRect(0, 0, kanvas.width, kanvas.height);
    keadaan.sumber = await bukaKamera();
    aturPerangkai(); keadaan.perangkai.terakhir = null; // riwayat tebakan dikosongkan, subtitle tetap
    keadaan.kameraMati = false; keadaan.gagal = 0; keadaan.waktuLalu = 0;
    keadaan.jalan = true;
    aturTombolKamera(true);
    if (keadaan.arah !== tujuan) pesan("Kamera belakang tidak ditemukan", 4000);
    else pesan(tujuan === "user" ? "Kamera depan" : "Kamera belakang");
    mulaiLoop();
  } catch (e) {
    console.error(e);
    matikanKamera(e.name === "NotAllowedError" ? "Izin kamera ditolak" : "Kamera tidak bisa dibuka. Tekan Kamera untuk mencoba lagi");
  } finally {
    sedangGantiKamera = false;
  }
}

// ---------- kunci zoom (HP): ketuk dua kali / cubit tidak memperbesar halaman ----------
// CSS touch-action sudah menangani Android dan iPhone baru; ini cadangan untuk Safari, yang mengabaikan
// user-scalable=no. Ctrl + dan Ctrl - di laptop tetap berfungsi.
for (const nama of ["gesturestart", "gesturechange"]) document.addEventListener(nama, (e) => e.preventDefault(), { passive: false });
document.addEventListener("touchmove", (e) => { if (e.touches.length > 1) e.preventDefault(); }, { passive: false });
document.addEventListener("dblclick", (e) => e.preventDefault());

// ---------- tombol & keyboard ----------
if (!document.documentElement.requestFullscreen) document.querySelector('[data-aksi="layar"]').hidden = true; // iPhone: tidak didukung
document.querySelectorAll("[data-aksi]").forEach((b) => b.addEventListener("click", () => aksi(b.dataset.aksi)));
document.querySelectorAll(".mode button").forEach((b) => b.addEventListener("click", () => gantiSistem(b.dataset.sistem)));
$("contekan-gambar").addEventListener("click", () => $("contekan").classList.toggle("besar"));
document.addEventListener("keydown", (e) => {
  if (e.ctrlKey || e.metaKey || e.altKey) return;
  const peta = { " ": "spasi", Backspace: "hapus", c: "bersihkan", s: "suara", h: "contekan", f: "layar", k: "kamera", d: "deteksi" };
  const k = e.key.length === 1 ? e.key.toLowerCase() : e.key;
  if (k === "m") {
    const urutan = keadaan.pengaturan?.sistem || [];
    gantiSistem(urutan[(urutan.indexOf(keadaan.sistem) + 1) % urutan.length]);
  } else if (peta[k]) aksi(peta[k]);
  else return;
  e.preventDefault();
});

$("tombol-mulai").addEventListener("click", async () => {
  const tombol = $("tombol-mulai");
  tombol.disabled = true;
  try {
    suara.siapkan();
    await siapModel;
    keadaan.sumber = params.get("tiruan") ? await bukaTiruan(params.get("tiruan")) : await bukaKamera();
    if (params.get("sistem")) await gantiSistem(params.get("sistem"));
    $("mulai").hidden = true;
    keadaan.jalan = true;
    aturTombolKamera(true);
    mulaiLoop();
  } catch (e) {
    console.error(e);
    $("status-muat").textContent = e.name === "NotAllowedError"
      ? "Izin kamera ditolak. Izinkan kamera di pengaturan browser, lalu coba lagi."
      : `Kamera tidak bisa dibuka: ${e.message}`;
    tombol.disabled = false;
  }
});

const siapModel = muatSemua().then(() => {
  $("status-muat").textContent = "Siap.";
  suara.muatLatar(); // paket kata menyusul setelah pembaca tangan siap
}).catch((e) => {
  console.error(e);
  $("status-muat").textContent = `Gagal memuat: ${e.message}. Periksa koneksi internet, lalu muat ulang halaman.`;
  throw e;
});
