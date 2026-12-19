// Suara website: setiap huruf dan kata apa pun harus punya bunyi, dan bunyinya berasal dari paket sendiri (T52).
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { antrean, bacaPaket, bongkar, potongan, sukuKata } from "../js/suara.js";

const isi = {};
for (const nama of ["huruf.bin", "kata.bin"]) {
  const b = readFileSync(new URL(`../audio/${nama}`, import.meta.url));
  const buf = b.buffer.slice(b.byteOffset, b.byteOffset + b.length);
  bacaPaket(buf);
  const n = new DataView(buf).getUint32(0, true);
  for (const [k, [mulai, panjang]] of Object.entries(JSON.parse(new TextDecoder().decode(new Uint8Array(buf, 4, n))).klip)) {
    isi[k] = new Uint8Array(buf, 4 + n + mulai, panjang);
  }
}

test("26 huruf + halo ada, bersuara, dan volumenya seragam", () => {
  for (const k of [..."ABCDEFGHIJKLMNOPQRSTUVWXYZ", "halo"]) {
    const s = bongkar(isi[k]);
    const puncak = s.reduce((m, v) => Math.max(m, Math.abs(v)), 0);
    assert.ok(puncak > 0.5 && puncak < 1, `${k}: puncak ${puncak}`);
    assert.ok(s.length / 16000 > 0.2 && s.length / 16000 < 1, `${k}: ${s.length / 16000} dtk`);
  }
});

test("pemenggalan suku kata", () => {
  const kasus = { rama: "ra ma", bintang: "bin tang", tangan: "ta ngan", nyanyi: "nya nyi", sabtu: "sap tu", budi: "bu di",
    putra: "put ra", teks: "tek se", fajar: "fa jar", vino: "fi no", khalid: "ka lit", muhammad: "mu ha mat", pantai: "pan ta i", bmt: "" };
  for (const [kata, harap] of Object.entries(kasus)) assert.equal(sukuKata(kata).join(" "), harap, kata);
});

test("kata utuh didahulukan, huruf tunggal dan kata tanpa vokal dieja", () => {
  assert.deepEqual(potongan("HALO"), ["halo"]);
  assert.deepEqual(potongan("a"), ["A"]);
  assert.deepEqual(potongan("BMT"), ["B", "M", "T"]);
  assert.deepEqual(potongan("Rama"), ["-ra", "-ma"]);
});

test("50.000 kata acak: semua potongan ada di paket", () => {
  let benih = 7;
  const acak = (n) => { benih = (benih * 1103515245 + 12345) % 2147483648; return Math.floor(benih / 65536) % n; };
  for (let i = 0; i < 50000; i++) {
    const kata = Array.from({ length: 1 + acak(9) }, () => String.fromCharCode(97 + acak(26))).join("");
    const p = potongan(kata);
    assert.ok(p.length, kata);
    for (const k of p) assert.ok(k in isi, `${kata} -> ${k}`);
  }
});

test("tidak memakai suara bawaan perangkat", () => {
  assert.doesNotMatch(readFileSync(new URL("../js/suara.js", import.meta.url), "utf8"), /speechSynthesis|SpeechSynthesisUtterance/);
});

test("spasi membaca ulang seluruh kalimat: setiap kata berbunyi, antar-kata diberi jeda", () => {
  const ada = (k) => k in isi;
  const daftar = antrean("HALO NAMAKU", ada);
  assert.equal(daftar[0][0], "halo");                 // kata pertama dari klip utuh
  assert.ok(daftar.length >= 2);
  for (const [kunci] of daftar) assert.ok(kunci in isi, `klip ${kunci} tidak ada`);
  assert.ok(daftar[0][1] > 0, "jeda setelah 'halo' harus positif");
  assert.ok(daftar.at(-1)[1] > 0);
  // "halo" saja = satu klip; kalimat makin panjang = antrean makin panjang, urutan kata tetap
  assert.deepEqual(antrean("HALO", ada).map((x) => x[0]), ["halo"]);
  const tiga = antrean("HALO NAMAKU RAMA", ada).map((x) => x[0]);
  assert.deepEqual(tiga.slice(0, daftar.length), daftar.map((x) => x[0]));
});
