// Suara Isyara: SATU suara (rekaman "Microsoft Andika") untuk semua perangkat. Suara bawaan browser/HP
// sengaja tidak dipakai, karena tiap perangkat membaca berbeda (ada yang menyebut "huruf besar H", T52).
// Isi web/audio/ dibuat scripts/suara_web.py: huruf.bin (A-Z + kata demo) dan kata.bin (kata umum + suku kata).
// Kata yang tidak ada di daftar dirangkai dari suku kata: "rama" -> "ra" + "ma".

const VERSI_URL = new URL(import.meta.url).search; // sama dengan app.js (T44)
const JEDA_SAMBUNG = -0.04; // suku kata ditumpuk 40 ms supaya tidak patah-patah
const JEDA_KATA = 0.06;     // jeda antar-kata saat kalimat dibaca ulang ("halo" ... "namaku")
const klip = new Map();     // kunci -> {hz, bait, jadi}; "H", "halo", atau "-ha" (suku kata)
let ctx = null;
let berbunyi = [];
let giliran = 0;
let muatKata = null;

// ---------- paket suara ----------
const LANGKAH = [7, 8, 9, 10, 11, 12, 13, 14, 16, 17, 19, 21, 23, 25, 28, 31, 34, 37, 41, 45, 50, 55, 60, 66, 73, 80, 88, 97,
  107, 118, 130, 143, 157, 173, 190, 209, 230, 253, 279, 307, 337, 371, 408, 449, 494, 544, 598, 658, 724, 796,
  876, 963, 1060, 1166, 1282, 1411, 1552, 1707, 1878, 2066, 2272, 2499, 2749, 3024, 3327, 3660, 4026, 4428,
  4871, 5358, 5894, 6484, 7132, 7845, 8630, 9493, 10442, 11487, 12635, 13899, 15289, 16818, 18500, 20350,
  22385, 24623, 27086, 29794, 32767];
const GESER = [-1, -1, -1, -1, 2, 4, 6, 8];

/** IMA ADPCM 4-bit -> sampel -1..1. Kebalikan adpcm() di scripts/suara_web.py. */
export function bongkar(bait) {
  const hasil = new Float32Array(bait.length * 2);
  let tebak = 0, i = 0;
  for (let n = 0; n < hasil.length; n++) {
    const k = n % 2 ? bait[n >> 1] >> 4 : bait[n >> 1] & 15;
    const langkah = LANGKAH[i];
    const naik = (langkah >> 3) + (k & 4 ? langkah : 0) + (k & 2 ? langkah >> 1 : 0) + (k & 1 ? langkah >> 2 : 0);
    tebak = Math.max(-32768, Math.min(32767, k & 8 ? tebak - naik : tebak + naik));
    i = Math.max(0, Math.min(88, i + GESER[k & 7]));
    hasil[n] = tebak / 32768;
  }
  return hasil;
}

/** Isi file .bin -> daftar klip. */
export function bacaPaket(buffer) {
  const n = new DataView(buffer).getUint32(0, true);
  const { hz, klip: isi } = JSON.parse(new TextDecoder().decode(new Uint8Array(buffer, 4, n)));
  for (const [kunci, [mulai, panjang]] of Object.entries(isi)) {
    klip.set(kunci, { hz, bait: new Uint8Array(buffer, 4 + n + mulai, panjang) });
  }
}

async function ambil(nama) {
  const r = await fetch(`audio/${nama}${VERSI_URL}`);
  if (!r.ok) throw new Error(`audio/${nama}: ${r.status}`);
  bacaPaket(await r.arrayBuffer());
}

/** Dipanggil saat halaman dimuat. Huruf ditunggu; kata menyusul di latar belakang (halaman tidak menunggu). */
export async function muat() {
  await ambil("huruf.bin");
  muatDaftarKata();
}

function muatDaftarKata() {
  muatKata ??= ambil("kata.bin").catch((e) => { console.warn("Suara kata belum termuat", e); muatKata = null; });
  return muatKata;
}

// ---------- kata -> potongan suara ----------
// Harus sama dengan AWAL / VOKAL / AKHIR di scripts/suara_web.py (dijaga web/tests/suara.test.mjs).
const VOKAL = "aiueo";
const AWAL = new Set(["b", "c", "d", "f", "g", "h", "j", "k", "l", "m", "n", "p", "r", "s", "t", "w", "y", "z", "ng", "ny", "sy"]);
// Bunyi di akhir suku kata. Dalam bahasa Indonesia "sabtu" terdengar "saptu", jadi b/d/g menjadi p/t/k.
const AKHIR = { h: "h", k: "k", l: "l", m: "m", n: "n", p: "p", r: "r", s: "s", t: "t", ng: "ng",
  b: "p", d: "t", g: "k", c: "t", j: "t", f: "p", z: "s", ny: "n", sy: "s" };

/** "bintang" -> ["bin", "tang"]. Kosong kalau kata tidak punya vokal (mis. "bmt": dieja per huruf). */
export function sukuKata(kata) {
  const bersih = kata.toLowerCase().replace(/[^a-z]/g, "").replace(/q/g, "k").replace(/v/g, "f").replace(/^x/, "s").replace(/x/g, "ks")
    .replace(/kh/g, "k").replace(/ph/g, "f").replace(/([dtbgc])h/g, "$1").replace(/([^aiueo])\1+/g, "$1");
  const bunyi = bersih.match(/ng|ny|sy|[a-z]/g) || [];
  const vokal = (b) => b !== undefined && VOKAL.includes(b);
  if (!bunyi.some(vokal)) return [];
  const hasil = [];
  for (let i = 0; i < bunyi.length;) {
    let awal = "";
    if (!vokal(bunyi[i])) awal = bunyi[i++];
    if (!vokal(bunyi[i])) { hasil.push(awal + "e"); continue; } // konsonan rangkap: "pr" -> "pe" + "r.."
    let suku = awal + bunyi[i++];
    if (bunyi[i] in AKHIR && !vokal(bunyi[i + 1])) suku += AKHIR[bunyi[i++]];
    hasil.push(suku);
  }
  return hasil;
}

/** Satu kata -> kunci klip yang diputar berurutan. */
export function potongan(kata, ada = (k) => klip.has(k)) {
  const kecil = kata.toLowerCase();
  if (/^[a-z]$/.test(kecil)) return [kecil.toUpperCase()];
  if (ada(kecil)) return [kecil];
  const suku = sukuKata(kecil).map((s) => `-${s}`);
  return suku.length ? suku : [...kecil.toUpperCase()].filter((h) => /[A-Z]/.test(h));
}

// ---------- memutar ----------
/** Dipanggil dari ketukan tombol: HP baru membolehkan suara setelah pengguna menyentuh layar. */
export function siapkan() {
  const Konteks = window.AudioContext || window.webkitAudioContext;
  if (!Konteks) return;
  try { if (navigator.audioSession) navigator.audioSession.type = "playback"; } catch { /* iPhone lama */ } // tetap bunyi walau iPhone mode senyap
  ctx ??= new Konteks();
  if (ctx.state !== "running") ctx.resume().catch(() => {});
}

export function hentikan() {
  giliran += 1;
  for (const s of berbunyi) { try { s.stop(); } catch { /* sudah selesai */ } }
  berbunyi = [];
}

/** Kalimat -> [[kunci klip, jeda sesudahnya], ...]. Suku kata dalam satu kata ditumpuk, antar-kata diberi jeda. */
export function antrean(kalimat, ada = (k) => klip.has(k)) {
  const hasil = [];
  for (const kata of kalimat.split(/[^\p{L}]+/u).filter(Boolean)) {
    const bagian = potongan(kata, ada);
    const sambung = bagian[0]?.startsWith("-") ? JEDA_SAMBUNG : 0.03;
    bagian.forEach((kunci, i) => hasil.push([kunci, i === bagian.length - 1 ? JEDA_KATA : sambung]));
  }
  return hasil;
}

function putar(daftar) {
  let waktu = ctx.currentTime + 0.02;
  for (const [kunci, jeda] of daftar) {
    const k = klip.get(kunci);
    if (!k) continue;
    if (!k.jadi) {
      const isi = bongkar(k.bait);
      k.jadi = ctx.createBuffer(1, isi.length, k.hz);
      k.jadi.copyToChannel(isi, 0);
    }
    const s = ctx.createBufferSource();
    s.buffer = k.jadi;
    s.connect(ctx.destination);
    s.start(waktu);
    berbunyi.push(s);
    waktu += k.jadi.duration + jeda;
  }
}

async function ucapkan(teks, kata) {
  if (!ctx) return;
  hentikan(); // jangan menumpuk antrean saat mengeja cepat
  const nomor = giliran;
  if (ctx.state !== "running") ctx.resume().catch(() => {}); // iPhone menjeda suara setelah telepon / pindah aplikasi
  if (!kata) { putar([[teks, 0]]); return; }
  const semua = teks.split(/[^\p{L}]+/u).filter(Boolean);
  if (semua.some((k) => k.length > 1 && !klip.has(k.toLowerCase()))) {
    const mulai = performance.now();
    await muatDaftarKata();
    if (nomor !== giliran || performance.now() - mulai > 3000) return; // sudah ada suara lain / terlalu terlambat
  }
  putar(antrean(teks)); // spasi: seluruh kalimat sejauh ini ("halo namaku"), dibaca ulang utuh
}

/** Kejadian dari Perangkai -> suara (sama seperti bunyikan() di scripts/jalankan.py). */
export function bunyikan(kejadian) {
  if (!kejadian) return;
  if (kejadian.jenis === "huruf") ucapkan(kejadian.teks, false);
  else if (kejadian.jenis === "kata" || kejadian.jenis === "spasi") ucapkan(kejadian.teks, true);
}
