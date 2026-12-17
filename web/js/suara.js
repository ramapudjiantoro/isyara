// Suara Isyara: SATU suara (rekaman suara neural "Gadis", id-ID) untuk semua perangkat. Suara bawaan
// browser/HP sengaja tidak dipakai, karena tiap perangkat membaca berbeda (ada yang menyebut "huruf besar H", T52).
// Isi web/audio/ dibuat scripts/suara_web.py: huruf.bin (A-Z + kata demo) dan kata.bin (kata umum + suku kata),
// berisi potongan MP3 (T56: dulu ADPCM 4-bit dari suara Andika, berdesis). MP3 dibaca browser sendiri lewat
// decodeAudioData, jadi tanpa library tambahan.
// Kata yang tidak ada di daftar dirangkai dari suku kata: "tomo" -> "to" + "mo".

const VERSI_URL = new URL(import.meta.url).search; // sama dengan app.js (T44)
const SAMBUNG = 0.025;  // suku kata ditumpuk 25 ms dan disilangkan pelan (crossfade) supaya tidak patah
const PUNCAK = 0.89;    // semua klip disamakan volumenya ke puncak ini
const klip = new Map(); // kunci -> {bait, jadi (AudioBuffer), janji}; "H", "halo", atau "-na" (suku kata)
let ctx = null;
let pengurai = null;    // OfflineAudioContext: bisa men-decode sebelum pengguna menyentuh layar
let berbunyi = [];
let giliran = 0;
let muatKata = null;

// ---------- paket suara ----------
/** Isi file .bin -> daftar klip. Mengembalikan daftar kuncinya. */
export function bacaPaket(buffer) {
  const n = new DataView(buffer).getUint32(0, true);
  const kepala = JSON.parse(new TextDecoder().decode(new Uint8Array(buffer, 4, n)));
  if (kepala.versi !== 2 || kepala.format !== "mp3") throw new Error("paket suara versi lama: jalankan scripts/suara_web.py");
  for (const [kunci, [mulai, panjang]] of Object.entries(kepala.klip)) {
    klip.set(kunci, { bait: new Uint8Array(buffer, 4 + n + mulai, panjang) });
  }
  return Object.keys(kepala.klip);
}

/** Sampel hasil decode -> sampel tanpa hening di ujung, volume seragam, ujung dihaluskan (tanpa bunyi "klik"). */
export function rapikan(sampel, hz) {
  let puncak = 0;
  for (const v of sampel) puncak = Math.max(puncak, Math.abs(v));
  if (puncak === 0) return sampel;
  // Ambang lunak (2% puncak): desis awal "s", "h", "f" tetap ikut, hening dan sisa MP3 dibuang.
  const ambang = puncak * 0.02;
  let awal = 0, akhir = sampel.length - 1;
  while (awal < akhir && Math.abs(sampel[awal]) < ambang) awal++;
  while (akhir > awal && Math.abs(sampel[akhir]) < ambang) akhir--;
  awal = Math.max(0, awal - Math.round(hz * 0.015));
  akhir = Math.min(sampel.length, akhir + Math.round(hz * 0.04));
  const hasil = sampel.slice(awal, akhir);
  const kali = PUNCAK / puncak;
  const halus = Math.min(Math.round(hz * 0.005), hasil.length >> 1);
  for (let i = 0; i < hasil.length; i++) {
    let g = kali;
    if (i < halus) g *= i / halus;
    else if (i >= hasil.length - halus) g *= (hasil.length - 1 - i) / halus;
    hasil[i] *= g;
  }
  return hasil;
}

function urai(bait) {
  pengurai ??= new (window.OfflineAudioContext || window.webkitOfflineAudioContext)(1, 1, 24000);
  const salinan = bait.slice().buffer; // decodeAudioData mengambil alih buffer-nya
  return new Promise((ok, gagal) => {
    const janji = pengurai.decodeAudioData(salinan, ok, gagal); // bentuk callback: Safari lama
    janji?.catch?.(gagal);
  });
}

/** Kunci -> AudioBuffer yang sudah dirapikan (di-decode sekali, lalu disimpan). */
function siapkanKlip(kunci) {
  const k = klip.get(kunci);
  if (!k) return Promise.resolve(null);
  k.janji ??= urai(k.bait).then((b) => {
    const isi = rapikan(b.getChannelData(0), b.sampleRate);
    const jadi = (ctx || pengurai).createBuffer(1, isi.length, b.sampleRate);
    jadi.copyToChannel ? jadi.copyToChannel(isi, 0) : jadi.getChannelData(0).set(isi);
    k.jadi = jadi;
    return jadi;
  }).catch((e) => { console.warn(`Suara "${kunci}" gagal di-decode`, e); k.janji = null; return null; });
  return k.janji;
}

async function ambil(nama) {
  const r = await fetch(`audio/${nama}${VERSI_URL}`);
  if (!r.ok) throw new Error(`audio/${nama}: ${r.status}`);
  return bacaPaket(await r.arrayBuffer());
}

/** Dipanggil saat halaman dimuat. Huruf ditunggu dan langsung di-decode (supaya bunyi tanpa jeda). */
export async function muat() {
  const kunci = await ambil("huruf.bin");
  await Promise.all(kunci.map(siapkanKlip));
}

/** Paket kata (+-15 MB) diunduh di latar SETELAH pembaca tangan siap, supaya tidak berebut sinyal dengan
 *  MediaPipe di HP. Kalau kata dibutuhkan lebih dulu, ucapkan() memuatnya saat itu juga. */
export function muatLatar() {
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

/** Kata-kata (tiap kata = daftar AudioBuffer) -> dijadwalkan berurutan. Suku kata dalam SATU kata ditumpuk
 *  25 ms dan disilangkan pelan (crossfade); antar-kata diberi jeda pendek seperti orang bicara. */
function jadwalkan(kataKata) {
  let waktu = ctx.currentTime + 0.01;
  for (const bagian of kataKata) {
    const sambung = bagian.length > 1 && bagian.suku;
    bagian.forEach((b, i) => {
      const s = ctx.createBufferSource();
      s.buffer = b;
      let ujung = s;
      if (sambung) {
        const g = ctx.createGain();
        const masuk = i > 0, keluar = i < bagian.length - 1;
        g.gain.setValueAtTime(masuk ? 0 : 1, waktu);
        if (masuk) g.gain.linearRampToValueAtTime(1, waktu + SAMBUNG);
        if (keluar) {
          g.gain.setValueAtTime(1, waktu + b.duration - SAMBUNG);
          g.gain.linearRampToValueAtTime(0, waktu + b.duration);
        }
        s.connect(g);
        ujung = g;
      }
      ujung.connect(ctx.destination);
      s.start(waktu);
      berbunyi.push(s);
      const lanjut = i < bagian.length - 1;
      waktu += b.duration + (lanjut ? (sambung ? -SAMBUNG : 0.06) : 0); // kata tanpa vokal (BMT): huruf diberi jeda
    });
    waktu += 0.06;
  }
}

/** Teks -> kunci klip per kata. Huruf tunggal (kata=false) = satu klip. */
function susun(teks, kata) {
  if (!kata) return [[teks]];
  return teks.split(/[^\p{L}]+/u).filter(Boolean).map((k) => potongan(k));
}

async function ucapkan(teks, kata) {
  if (!ctx) return;
  hentikan(); // jangan menumpuk antrean saat mengeja cepat
  const nomor = giliran;
  const mulai = performance.now();
  if (ctx.state !== "running") ctx.resume().catch(() => {}); // iPhone menjeda suara setelah telepon / pindah aplikasi
  if (kata && teks.split(/[^\p{L}]+/u).some((k) => k.length > 1 && !klip.has(k.toLowerCase()))) await muatDaftarKata();
  const kunci = susun(teks, kata);
  const kataKata = await Promise.all(kunci.map(async (daftar) => {
    const b = (await Promise.all(daftar.map(siapkanKlip))).filter(Boolean);
    b.suku = daftar[0]?.startsWith("-");
    return b;
  }));
  if (nomor !== giliran || performance.now() - mulai > 3000) return; // sudah ada suara lain / terlalu terlambat
  jadwalkan(kataKata);
}

/** Kejadian dari Perangkai -> suara (sama seperti bunyikan() di scripts/jalankan.py). */
export function bunyikan(kejadian) {
  if (!kejadian) return;
  if (kejadian.jenis === "huruf") ucapkan(kejadian.teks, false);
  else if (kejadian.jenis === "kata" || kejadian.jenis === "spasi") ucapkan(kejadian.teks, true);
}

// Untuk uji otomatis & debugging dari console (tidak dipakai aplikasi).
export const _uji = { klip, siapkanKlip, ucapkan, get ctx() { return ctx; } };
