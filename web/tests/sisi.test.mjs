// T43 (08-12-2026): MediaPipe Tasks JS memberi label sisi tangan TERBALIK dibanding MediaPipe Python.
// Tanpa penukaran (sisiPython), tangan kanan di website ikut dicerminkan dan huruf SIBI C, G, H, P, Q, T, Z
// salah terbaca (H -> U pada uji live Rama). Jalankan dari folder repo:  node --test web/tests
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";

import { sisiPython } from "../js/fitur.js";
import { Model } from "../js/model.js";

const baca = (nama) => JSON.parse(readFileSync(new URL(nama, import.meta.url), "utf8"));

test("sisiPython menukar Left <-> Right, label lain tetap", () => {
  assert.equal(sisiPython("Left"), "Right");
  assert.equal(sisiPython("Right"), "Left");
  assert.equal(sisiPython(undefined), undefined);
});

test("frame H asli (uji live Rama): dengan sisiPython terbaca H, tanpa itu terbaca salah", () => {
  const f = baca("frame_h_rama.json");
  const aturan = baca("../model/aturan.json");
  const model = new Model(baca("../model/sibi.json"));
  const rasio = f.tinggi / f.lebar;
  assert.equal(sisiPython(f.label_js), f.label_python);
  const benar = model.tebak([f.titik], rasio, [sisiPython(f.label_js)], aturan.RASIO_DATA_LAMA);
  assert.equal(benar.label, f.huruf);
  assert.ok(benar.yakin >= aturan.AMBANG_CONFIDENCE, `keyakinan ${benar.yakin}`);
  const lama = model.tebak([f.titik], rasio, [f.label_js], aturan.RASIO_DATA_LAMA);
  assert.notEqual(lama.label, f.huruf); // bukti test ini memang menangkap bug lama (dulu: U 100%)
});
