// Kasus-kasus tests/test_penyaring.py (Python), diulang untuk versi web.
import assert from "node:assert/strict";
import { test } from "node:test";

import { PemantauGerak, Penyaring, Perangkai } from "../js/penyaring.js";

test("PemantauGerak: diam setelah jeda, bergerak saat bentuk berubah (sama dengan Python)", () => {
  const bentuk = (geser) => [Array.from({ length: 21 }, (_, i) => [i * 0.1 + geser, 0, 0])];
  const p = new PemantauGerak(0.05, 5);
  const hasil = Array.from({ length: 8 }, () => p.tambah(bentuk(0)));
  assert.deepEqual(hasil, [false, false, false, false, false, true, true, true]);
  assert.equal(p.tambah(bentuk(0.5)), false); // berubah 0,5 > batas 0,05
  assert.equal(p.tambah([]), false);
  assert.equal(p.riwayat.length, 0);
  assert.equal(new PemantauGerak(null).tambah(bentuk(0)), true); // model lama tanpa kalibrasi
});

const isi = (p, data) => { let h = null; for (const [l, y] of data) h = p.tambah(l, y); return h; };
const kali = (x, n) => Array(n).fill(x);

function eja(r, pose, framePerPose = 12, jeda = 6) {
  const hasil = [];
  for (const x of pose) {
    for (let i = 0; i < framePerPose; i++) hasil.push(r.tambah(x));
    for (let i = 0; i < jeda; i++) hasil.push(r.tambah(null));
  }
  return hasil.filter(Boolean);
}

function tahan(r, label, detik, mulai, fps = 20) {
  let t = mulai;
  for (let i = 0; i < Math.trunc(detik * fps); i++) { t = mulai + i / fps; r.tambah(label, t); }
  return t;
}

test("penyaring butuh jendela penuh dan mayoritas", () => {
  let p = new Penyaring(10, 0.7);
  assert.equal(isi(p, kali(["A", 0.9], 9)), null);
  assert.equal(p.tambah("A", 0.9), "A");
  p = new Penyaring(10, 0.7);
  assert.equal(isi(p, [...kali(["A", 0.9], 5), ...kali(["B", 0.9], 5)]), null);
});

test("keyakinan rendah tidak dihitung", () => {
  assert.equal(isi(new Penyaring(10, 0.7), kali(["A", 0.5], 10)), null);
  assert.equal(isi(new Penyaring(10, 0.7), [...kali(["A", 0.9], 6), ...kali(["B", 0.6], 4)]), "A");
});

test("huruf tidak berulang tanpa jeda, kembar setelah jeda", () => {
  let r = new Perangkai({ jedaMin: 5 });
  const keluar = ["A", "A", "A", null, "A", "B", "B"].map((x) => r.tambah(x)).map((k) => (k ? k.teks : null));
  assert.deepEqual(keluar, ["A", null, null, null, null, "B", null]);
  assert.equal(r.teks, "AB");
  r = new Perangkai({ jedaMin: 5 });
  for (const x of ["L", ...kali(null, 5), "L"]) r.tambah(x);
  assert.equal(r.teks, "LL");
});

test("spasi, hapus, bersihkan", () => {
  const r = new Perangkai();
  r.tambah("A"); r.spasi(); r.spasi();
  assert.equal(r.teks, "A ");
  r.hapus(); assert.equal(r.teks, "A");
  r.bersihkan(); assert.equal(r.teks, "");
  assert.deepEqual(r.tambah("A"), { jenis: "huruf", teks: "A" });
});

test("pose SPASI menutup kata dan membaca ulang seluruh kalimat", () => {
  const r = new Perangkai();
  const k = eja(r, [..."HALO", "SPASI", ..."NAMAKU", "SPASI", ..."RAMA", "SPASI"]);
  assert.equal(r.teks, "HALO NAMAKU RAMA ");
  assert.deepEqual(k.filter((x) => x.jenis === "spasi").map((x) => x.teks), ["HALO", "HALO NAMAKU", "HALO NAMAKU RAMA"]);
});

test("spasi membaca ulang isyarat kata, mengikuti hapus dan bersihkan", () => {
  const r = new Perangkai({ teksKata: { K001: "TERIMA KASIH" } });
  const k = eja(r, ["K001", ..."BUDI", "SPASI"]);
  assert.deepEqual(k.at(-1), { jenis: "spasi", teks: "TERIMA KASIH BUDI" });
  eja(r, [..."XY", "HAPUS", "HAPUS", ..."YA", "SPASI"]);
  assert.equal(r.teks, "TERIMA KASIH BUDI YA ");
  r.bersihkan();
  assert.deepEqual(eja(r, [..."OK", "SPASI"]).at(-1), { jenis: "spasi", teks: "OK" });
});

test("pose HAPUS membetulkan typo", () => {
  const r = new Perangkai();
  const k = eja(r, [..."ISYRA", "HAPUS", "HAPUS", ..."ARA"]);
  assert.equal(r.teks, "ISYARA");
  assert.deepEqual(k.filter((x) => x.jenis === "hapus").map((x) => x.teks), ["A", "R"]);
});

test("HAPUS sebentar hanya menghapus satu", () => {
  const r = new Perangkai({ jedaMin: 5 });
  [..."ABCD"].forEach((x, i) => { r.tambah(x, i); for (let j = 0; j < 6; j++) r.tambah(null, i); });
  tahan(r, "HAPUS", 0.9, 10); // kurang dari tunda 1 dtk: hanya 1 terhapus
  assert.equal(r.teks, "ABC");
});

test("HAPUS ditahan terus menghapus seperti backspace", () => {
  const r = new Perangkai();
  r.potongan.push(..."ISYARAKU");
  tahan(r, "HAPUS", 2.6, 0, 16); // hapus di 0; 1,0; 1,5; 2,0; 2,5 dtk
  assert.equal(r.teks, "ISY");
});

test("HAPUS ditahan berhenti saat pose berganti, aman saat kosong", () => {
  const r = new Perangkai();
  r.potongan.push("A", "B");
  const t = tahan(r, "HAPUS", 5, 0);
  assert.equal(r.teks, "");
  r.tambah("C", t + 0.05);
  tahan(r, "C", 2, t + 0.1);
  assert.equal(r.teks, "C");
});

test("frame ragu sesaat tidak memutus hapus berulang", () => {
  const r = new Perangkai({ jedaMin: 5 });
  r.potongan.push(..."ABCDEFGH");
  tahan(r, "HAPUS", 1.2, 0);
  for (let i = 0; i < 3; i++) r.tambah(null, 1.25 + i * 0.05);
  tahan(r, "HAPUS", 0.5, 1.4);
  assert.equal(r.teks, "ABCDE");
});

test("hapus lalu huruf yang sama langsung bisa masuk; hapus spasi aman", () => {
  let r = new Perangkai();
  for (const x of ["A", null, null, null, null, null, "B", "HAPUS", "B"]) r.tambah(x);
  assert.equal(r.teks, "AB");
  r = new Perangkai();
  eja(r, ["A", "SPASI", "HAPUS", "HAPUS", "HAPUS"]);
  assert.equal(r.teks, "");
});

test("penyaring + perangkai dengan tebakan bergoyang", () => {
  const p = new Penyaring(10, 0.7), r = new Perangkai();
  const aliran = [];
  for (const x of ["A", "B", "SPASI", "C", "HAPUS"]) {
    aliran.push(...kali([x, 0.95], 15), ["Q", 0.9], ["Z", 0.6], [null, 0], ...kali([null, 0], 8));
  }
  const k = aliran.map(([l, y]) => r.tambah(p.tambah(l, y))).filter(Boolean);
  assert.equal(r.teks, "AB ");
  assert.deepEqual(k.map((x) => x.jenis), ["huruf", "huruf", "spasi", "huruf", "hapus"]);
});
