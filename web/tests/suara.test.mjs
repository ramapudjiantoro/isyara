// Suara website: setiap huruf dan kata apa pun harus punya bunyi, dan bunyinya berasal dari paket sendiri (T52, T56).
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { bacaPaket, potongan, rapikan, sukuKata } from "../js/suara.js";

const isi = {};
for (const nama of ["huruf.bin", "kata.bin"]) {
  const b = readFileSync(new URL(`../audio/${nama}`, import.meta.url));
  const buf = b.buffer.slice(b.byteOffset, b.byteOffset + b.length);
  bacaPaket(buf);
  const n = new DataView(buf).getUint32(0, true);
  const kepala = JSON.parse(new TextDecoder().decode(new Uint8Array(buf, 4, n)));
  assert.equal(kepala.versi, 2);
  for (const [k, [mulai, panjang]] of Object.entries(kepala.klip)) isi[k] = new Uint8Array(buf, 4 + n + mulai, panjang);
}

// MP3 sah = diawali tanda sinkron frame (11 bit bernilai 1) atau tag ID3.
const mp3 = (b) => (b[0] === 0xff && (b[1] & 0xe0) === 0xe0) || (b[0] === 0x49 && b[1] === 0x44 && b[2] === 0x33);

test("26 huruf + halo ada di huruf.bin dan berupa MP3 yang wajar", () => {
  for (const k of [..."ABCDEFGHIJKLMNOPQRSTUVWXYZ", "halo"]) {
    assert.ok(isi[k], `${k} tidak ada`);
    assert.ok(mp3(isi[k]), `${k}: bukan MP3`);
    // 48 kbps: 0,15-2 detik bunyi + hening bawaan = kira-kira 1-15 KB
    assert.ok(isi[k].length > 1000 && isi[k].length < 15000, `${k}: ${isi[k].length} byte`);
  }
});

test("setiap kata di aset/kata_umum.txt punya rekaman utuh", () => {
  const teks = readFileSync(new URL("../../aset/kata_umum.txt", import.meta.url), "utf8");
  const kata = teks.split("\n").filter((b) => !b.startsWith("#")).flatMap((b) => b.split(/\s+/)).filter(Boolean);
  assert.ok(new Set(kata).size > 1500);
  for (const k of kata) {
    assert.ok(isi[k] || isi[k.toUpperCase()], `kata "${k}" tidak ada di paket`);
    assert.ok(mp3(isi[k] || isi[k.toUpperCase()]), `kata "${k}": bukan MP3`);
  }
});

test("pemenggalan suku kata", () => {
  const kasus = { rama: "ra ma", bintang: "bin tang", tangan: "ta ngan", nyanyi: "nya nyi", sabtu: "sap tu", budi: "bu di",
    putra: "put ra", teks: "tek se", fajar: "fa jar", vino: "fi no", khalid: "ka lit", muhammad: "mu ha mat", pantai: "pan ta i", bmt: "" };
  for (const [kata, harap] of Object.entries(kasus)) assert.equal(sukuKata(kata).join(" "), harap, kata);
});

test("kata utuh didahulukan, huruf tunggal dan kata tanpa vokal dieja", () => {
  assert.deepEqual(potongan("HALO"), ["halo"]);
  assert.deepEqual(potongan("Rama"), ["rama"]); // nama umum kini direkam utuh
  assert.deepEqual(potongan("a"), ["A"]);
  assert.deepEqual(potongan("BMT"), ["B", "M", "T"]);
  assert.deepEqual(potongan("Tomo"), ["-to", "-mo"]); // tidak ada di daftar: dirangkai
});

test("50.000 kata acak: semua potongan ada di paket dan berupa MP3", () => {
  let benih = 7;
  const acak = (n) => { benih = (benih * 1103515245 + 12345) % 2147483648; return Math.floor(benih / 65536) % n; };
  for (let i = 0; i < 50000; i++) {
    const kata = Array.from({ length: 1 + acak(9) }, () => String.fromCharCode(97 + acak(26))).join("");
    const p = potongan(kata);
    assert.ok(p.length, kata);
    for (const k of p) assert.ok(k in isi && mp3(isi[k]), `${kata} -> ${k}`);
  }
});

test("rapikan: hening dibuang, desis lemah di awal tetap ada, volume seragam, ujung tanpa klik", () => {
  const hz = 24000;
  const s = new Float32Array(hz); // 1 detik: 0,3 dtk hening, 0,05 dtk desis lemah ("s"), 0,3 dtk bunyi, sisanya hening
  for (let i = 7200; i < 8400; i++) s[i] = 0.01 * Math.sin(i * 2.1);
  for (let i = 8400; i < 15600; i++) s[i] = 0.3 * Math.sin(i / 5);
  const r = rapikan(s, hz);
  const puncak = r.reduce((m, v) => Math.max(m, Math.abs(v)), 0);
  assert.ok(Math.abs(puncak - 0.89) < 0.01, `puncak ${puncak}`);
  assert.ok(r.length / hz > 0.35 && r.length / hz < 0.45, `panjang ${r.length / hz} dtk`); // desis ikut, hening tidak
  assert.ok(Math.abs(r[0]) < 1e-6 && Math.abs(r[r.length - 1]) < 1e-6, "ujung harus nol (tanpa klik)");
});

test("tidak memakai suara bawaan perangkat", () => {
  assert.doesNotMatch(readFileSync(new URL("../js/suara.js", import.meta.url), "utf8"), /speechSynthesis|SpeechSynthesisUtterance/);
});

test("daftar suku kata sama dengan scripts/suara_web.py", () => {
  const py = readFileSync(new URL("../../scripts/suara_web.py", import.meta.url), "utf8");
  const js = readFileSync(new URL("../js/suara.js", import.meta.url), "utf8");
  const awalPy = JSON.parse(py.match(/^AWAL = (\[.*\])$/m)[1].replace(/'/g, '"')).filter(Boolean);
  const awalJs = JSON.parse(`[${js.match(/const AWAL = new Set\(\[(.*)\]\)/)[1]}]`);
  assert.deepEqual(awalPy, awalJs);
  assert.equal(JSON.parse(py.match(/^VOKAL = (\[.*\])$/m)[1]).join(""), js.match(/const VOKAL = "(\w+)"/)[1]);
});
