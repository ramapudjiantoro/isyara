// Bukti bahwa versi web menghitung hal yang SAMA dengan aplikasi laptop (Python).
// Jalankan dari folder repo:  node --test web/tests
// Kunci jawaban (uji_<sistem>.json) dibuat oleh scripts/ekspor_web.py dari rekaman asli.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";

import { bentukTangan, perubahanBentuk, untukSistem } from "../js/fitur.js";
import { Model } from "../js/model.js";

const baca = (nama) => JSON.parse(readFileSync(new URL(nama, import.meta.url), "utf8"));
const pengaturan = baca("../model/aturan.json");

for (const sistem of pengaturan.sistem) {
  const uji = baca(`uji_${sistem}.json`).kasus;
  const model = new Model(baca(`../model/${sistem}.json`));

  test(`${sistem}: fitur JS sama dengan Python`, () => {
    let selisihMaks = 0;
    for (const k of uji) {
      const f = untukSistem(sistem, k.tangan, k.rasio, k.sisi, pengaturan.RASIO_DATA_LAMA);
      assert.equal(f.length, k.fitur.length);
      f.forEach((v, i) => { selisihMaks = Math.max(selisihMaks, Math.abs(v - k.fitur[i])); });
    }
    console.log(`  ${sistem}: selisih fitur terbesar ${selisihMaks.toExponential(2)} (${uji.length} kasus)`);
    assert.ok(selisihMaks < 1e-3, `selisih fitur ${selisihMaks}`);
  });

  test(`${sistem}: tebakan JS sama dengan Python`, () => {
    let samaLabel = 0, samaYakin = 0;
    for (const k of uji) {
      const h = model.tebak(k.tangan, k.rasio, k.sisi, pengaturan.RASIO_DATA_LAMA);
      if (h.label === k.label) samaLabel++;
      if (Math.abs(h.yakin - k.yakin) < 1e-6) samaYakin++;
    }
    console.log(`  ${sistem}: label sama ${samaLabel}/${uji.length}, keyakinan sama ${samaYakin}/${uji.length}`);
    assert.ok(samaLabel / uji.length >= 0.995, `label sama hanya ${samaLabel}/${uji.length}`);
  });

  test(`${sistem}: batas diam dan perubahan bentuk JS sama dengan Python (T37)`, () => {
    assert.ok(model.batasGerak > 0, "model belum dikalibrasi: latih ulang lalu ekspor");
    let selisihUbah = 0, nUbah = 0, lalu = null;
    for (const k of uji) {
      const b = bentukTangan(k.tangan, k.rasio, pengaturan.RASIO_DATA_LAMA);
      if (lalu && k.ubah_dari_sebelumnya !== null) {
        selisihUbah = Math.max(selisihUbah, Math.abs(perubahanBentuk(lalu, b) - k.ubah_dari_sebelumnya)); nUbah++;
      }
      lalu = b;
    }
    console.log(`  ${sistem}: batas diam ${model.batasGerak.toFixed(3)}, selisih perubahan bentuk terbesar ${selisihUbah.toExponential(2)} (${nUbah} pasang)`);
    assert.ok(selisihUbah < 1e-4 && nUbah > 100);
  });
}
