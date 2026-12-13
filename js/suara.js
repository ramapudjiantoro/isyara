// Suara di browser. Pertama: suara bahasa Indonesia bawaan browser/HP (speechSynthesis).
// Kalau tidak ada: huruf A-Z diputar dari WAV (web/audio/, dibuat dari suara Windows "Andika"),
// kata ejaan hanya bersuara kalau WAV-nya ada (kata demo, web/audio/kata/, daftar KATA_WAV di aturan.json). Di iPhone, suara baru boleh bunyi setelah pengguna menekan tombol,
// jadi siapkan() dipanggil dari tombol "Mulai kamera".

let suaraIndonesia = null;
let siap = false;
const wav = {};
const VERSI_URL = new URL(import.meta.url).search; // sama dengan app.js (T44)
let kataWav = new Set();

/** Kata yang punya WAV cadangan (aturan.json KATA_WAV). */
export function aturKataWav(daftar) {
  kataWav = new Set(daftar || []);
}

function cariSuara() {
  const semua = window.speechSynthesis ? speechSynthesis.getVoices() : [];
  suaraIndonesia = semua.find((v) => v.lang === "id-ID") || semua.find((v) => v.lang.toLowerCase().startsWith("id")) || null;
}

export function siapkan() {
  if (window.speechSynthesis) {
    cariSuara();
    speechSynthesis.addEventListener?.("voiceschanged", cariSuara);
    speechSynthesis.speak(new SpeechSynthesisUtterance("")); // membuka izin suara (iOS)
  }
  siap = true;
}

function ucap(teks) {
  if (!suaraIndonesia) return false;
  const u = new SpeechSynthesisUtterance(teks);
  u.voice = suaraIndonesia;
  u.lang = suaraIndonesia.lang;
  speechSynthesis.cancel(); // jangan menumpuk antrean saat mengeja cepat
  speechSynthesis.speak(u);
  return true;
}

function putarHuruf(huruf) {
  if (!/^[A-Z]$/.test(huruf)) return;
  wav[huruf] ??= new Audio(`audio/${huruf}.wav${VERSI_URL}`);
  const a = wav[huruf];
  a.currentTime = 0;
  a.play().catch(() => {});
}

/** Kejadian dari Perangkai -> suara (sama seperti bunyikan() di scripts/jalankan.py). */
export function bunyikan(kejadian) {
  if (!siap || !kejadian) return;
  if (kejadian.jenis === "huruf") {
    if (!ucap(kejadian.teks)) putarHuruf(kejadian.teks);
  } else if (kejadian.jenis === "kata" || kejadian.jenis === "spasi") {
    const kata = kejadian.teks.toLowerCase(); // huruf kecil: dibaca sebagai kata, bukan dieja
    if (!ucap(kata) && kataWav.has(kata)) {
      wav[kata] ??= new Audio(`audio/kata/${kata}.wav${VERSI_URL}`);
      wav[kata].currentTime = 0;
      wav[kata].play().catch(() => {});
    }
  }
}

export function namaSuara() {
  return suaraIndonesia ? suaraIndonesia.name : "WAV huruf (suara Indonesia browser tidak ada)";
}
