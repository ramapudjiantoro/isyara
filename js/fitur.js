// Terjemahan 1:1 dari src/isyara/fitur.py (VERSI_FITUR 3, VERSI_DUA_TANGAN 2).
// 21 titik tangan MediaPipe -> angka ciri bentuk tangan. Kalau fitur.py berubah, file ini WAJIB
// ikut diubah, lalu jalankan scripts/ekspor_web.py dan `node --test web/tests`.
// Math.fround dipakai di langkah yang di Python memakai float32, supaya hasilnya sama persis.

const f32 = Math.fround;
const PERGELANGAN = 0, PANGKAL_JARI_TENGAH = 9;
const UJUNG_JARI = [4, 8, 12, 16, 20];
const PANGKAL_TELUNJUK = 5, UJUNG_TELUNJUK = 8, UJUNG_TENGAH = 12, PANGKAL_KELINGKING = 17;
const RUAS_JARI = [[0, 1, 2, 3, 4], [0, 5, 6, 7, 8], [0, 9, 10, 11, 12], [0, 13, 14, 15, 16], [0, 17, 18, 19, 20]];
const RENGGANG = [[[1, 2], [5, 6]], [[5, 6], [9, 10]], [[9, 10], [13, 14]], [[13, 14], [17, 18]], [[5, 8], [9, 12]]];
export const JUMLAH_FITUR = 37;

const kurang = (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]];
const titik3 = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
const panjang = (a) => Math.sqrt(titik3(a, a));
const silang3 = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
const satuan = (v) => { const p = panjang(v) + 1e-9; return [v[0] / p, v[1] / p, v[2] / p]; };
const sudut = (a, b) => Math.acos(Math.min(1, Math.max(-1, titik3(satuan(a), satuan(b)))));
const panjang32 = (a) => f32(Math.sqrt(f32(a[0] * a[0] + a[1] * a[1] + a[2] * a[2])));

/** titik: 21 x [x, y, z]. Geser ke pergelangan, skala dengan ukuran telapak. Hasil 21 x 3. */
export function normalisasi(titik, rasio = null) {
  if (titik.length !== 21) throw new Error(`Butuh 21 titik, dapat ${titik.length}`);
  const t = titik.map((p) => [f32(p[0]), rasio === null ? f32(p[1]) : f32(f32(p[1]) * f32(rasio)), f32(p[2])]);
  const relatif = t.map((p) => [f32(p[0] - t[0][0]), f32(p[1] - t[0][1]), f32(p[2] - t[0][2])]);
  const ukuran = panjang32(relatif[PANGKAL_JARI_TENGAH]);
  if (ukuran < 1e-6) throw new Error("Ukuran telapak nol; landmark tidak valid");
  return relatif.map((p) => [f32(p[0] / ukuran), f32(p[1] / ukuran), f32(p[2] / ukuran)]);
}

/** Tiga sumbu yang menempel di telapak: samping, ke jari tengah, keluar dari telapak. */
export function bingkaiTelapak(n) {
  const keJari = satuan(n[PANGKAL_JARI_TENGAH]);
  let keluar = satuan(silang3(n[PANGKAL_TELUNJUK], n[PANGKAL_KELINGKING]));
  const samping = satuan(silang3(keJari, keluar));
  keluar = silang3(samping, keJari);
  return [samping, keJari, keluar];
}

/** Satu tangan -> 37 angka. cermin=true untuk tangan kiri (SIBI, pemakai kidal). */
export function fiturLengkap(titik, rasio = null, cermin = false) {
  const n = normalisasi(titik, rasio);
  if (cermin) for (const p of n) p[0] = -p[0];
  const sumbu = bingkaiTelapak(n);
  const q = n.map((p) => sumbu.map((s) => titik3(p, s)));
  const hasil = [];
  for (const r of RUAS_JARI) {
    for (let i = 0; i < 3; i++) hasil.push(sudut(kurang(n[r[i + 1]], n[r[i]]), kurang(n[r[i + 2]], n[r[i + 1]])));
  }
  for (const [[a1, a2], [b1, b2]] of RENGGANG) hasil.push(sudut(kurang(n[a2], n[a1]), kurang(n[b2], n[b1])));
  for (let i = 0; i < 5; i++) {
    for (let j = i + 1; j < 5; j++) hasil.push(panjang(kurang(q[UJUNG_JARI[i]], q[UJUNG_JARI[j]])));
  }
  hasil.push((q[UJUNG_TELUNJUK][0] - q[UJUNG_TENGAH][0]) * Math.sign(q[PANGKAL_TELUNJUK][0] - q[PANGKAL_JARI_TENGAH][0]));
  hasil.push(...sumbu[1], ...sumbu[2]);
  return hasil;
}

/** Urutkan tangan dari KIRI ke KANAN layar (posisi pergelangan), maksimal 2. */
export function urutkanTangan(daftar) {
  // slice: daftar asli tidak ikut terurut
  return daftar.slice(0, 2).sort((a, b) => f32(a[PERGELANGAN][0]) - f32(b[PERGELANGAN][0]));
}

/** 1-2 tangan -> 103 angka (BISINDO). Tangan tidak dicerminkan. */
export function fiturDuaTangan(daftarTangan, rasio = null) {
  let daftar = urutkanTangan(daftarTangan);
  if (!daftar.length) throw new Error("Butuh minimal 1 tangan");
  if (rasio !== null) daftar = daftar.map((t) => t.map((p) => [f32(p[0]), f32(f32(p[1]) * f32(rasio)), f32(p[2])]));
  const bentuk = daftar.map((t) => fiturLengkap(t));
  while (bentuk.length < 2) bentuk.push(new Array(JUMLAH_FITUR).fill(0));
  let hubungan = new Array(28).fill(0);
  if (daftar.length === 2) {
    const [kiri, kanan] = daftar;
    const beda = (a, b) => [f32(a[0] - b[0]), f32(a[1] - b[1]), f32(a[2] - b[2])];
    const ukuran = f32(f32(panjang32(beda(kiri[PANGKAL_JARI_TENGAH], kiri[PERGELANGAN]))
      + panjang32(beda(kanan[PANGKAL_JARI_TENGAH], kanan[PERGELANGAN]))) / 2);
    if (ukuran < 1e-6) throw new Error("Ukuran telapak nol; landmark tidak valid");
    const geser = beda(kanan[PERGELANGAN], kiri[PERGELANGAN]).map((v) => f32(v / ukuran));
    const jarak = [];
    for (const a of UJUNG_JARI) for (const b of UJUNG_JARI) jarak.push(f32(panjang32(beda(kiri[a], kanan[b])) / ukuran));
    hubungan = [...geser, ...jarak];
  }
  return [...bentuk[0], ...bentuk[1], ...hubungan, daftar.length];
}

/** Bentuk tangan saja (21 x 3 ternormalisasi per tangan, urut kiri-kanan layar). Sama dengan fitur.bentuk_tangan. */
export function bentukTangan(daftarTangan, rasio = null, rasioDataLama = 360 / 640) {
  const r = rasio === null || rasio === undefined ? rasioDataLama : rasio;
  return urutkanTangan(daftarTangan).map((t) => normalisasi(t, r));
}

/** Rata-rata pergeseran titik antara dua bentuk tangan (satuan ukuran telapak). Sama dengan fitur.perubahan_bentuk. */
export function perubahanBentuk(a, b) {
  if (!a?.length || !b?.length || a.length !== b.length) return Infinity;
  let maks = 0;
  a.forEach((tangan, h) => {
    let jumlah = 0;
    tangan.forEach((p, i) => { jumlah += Math.hypot(p[0] - b[h][i][0], p[1] - b[h][i][1], p[2] - b[h][i][2]); });
    maks = Math.max(maks, jumlah / tangan.length);
  });
  return maks;
}

/**
 * Label sisi tangan MediaPipe Tasks (JS) -> label yang dipakai MediaPipe Python (mp.solutions).
 * Untuk gambar yang SAMA, keduanya memberi label TERBALIK (diuji 08-12-2026 pada frame huruf H asli:
 * Python "Right" 0,998, JS "Left" 0,987; T43). Model dilatih dengan label Python, dan SIBI mencerminkan
 * tangan "Left", jadi tanpa penukaran ini tangan kanan ikut dicerminkan dan H terbaca U/V.
 */
export function sisiPython(namaKategori) {
  return namaKategori === "Left" ? "Right" : namaKategori === "Right" ? "Left" : namaKategori;
}

/** Pintu tunggal fitur, sama dengan fitur.untuk_sistem di Python. */
export function untukSistem(sistem, daftarTangan, rasio, sisi = [], rasioDataLama = 360 / 640) {
  const r = rasio === null || rasio === undefined ? rasioDataLama : rasio;
  if (sistem === "bisindo") return fiturDuaTangan(daftarTangan, r);
  const kiri = sisi.length > 0 && sisi[0] === "Left";
  return fiturLengkap(daftarTangan[0], r, kiri);
}
