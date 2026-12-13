// Model pengenal isyarat di browser: penyetara skala -> (PCA, BISINDO saja) -> kNN k=9.
// Sama dengan pipeline scikit-learn di src/isyara/model.py; datanya dari web/model/<sistem>.json
// (dibuat scripts/ekspor_web.py). Keyakinan = porsi tetangga yang setuju (mis. 8 dari 9 = 89%).

import { untukSistem } from "./fitur.js?v=2b4c8ded88";

function dariBase64(teks) {
  const biner = atob(teks);
  const bait = new Uint8Array(biner.length);
  for (let i = 0; i < biner.length; i++) bait[i] = biner.charCodeAt(i);
  return new Float32Array(bait.buffer);
}

export class Model {
  constructor(data) {
    this.data = data;
    this.sistem = data.sistem;
    this.kelas = data.kelas;
    this.k = data.k;
    this.dimensi = data.dimensi;
    this.contoh = dariBase64(data.contoh);
    this.label = Int32Array.from(data.contoh_label);
    this.teksKata = data.teks_kata || {};
    this.batasGerak = data.batas_gerak ?? null; // perubahan bentuk lebih dari ini = tangan belum diam (T37)
    if (this.contoh.length !== this.label.length * this.dimensi) throw new Error("Data model rusak");
  }

  /** Vektor fitur -> angka yang dibandingkan kNN. */
  ubah(x) {
    const d = this.data;
    let z = x.map((v, i) => Math.fround((Math.fround(v) - d.skala_mean[i]) / d.skala_std[i]));
    if (d.pca_komponen) {
      const tengah = z.map((v, i) => v - d.pca_mean[i]);
      z = d.pca_komponen.map((baris) => Math.fround(baris.reduce((s, b, i) => s + b * tengah[i], 0)));
    }
    return z;
  }

  /** Vektor fitur -> {label, yakin}. */
  tebakFitur(x) {
    const z = this.ubah(x);
    const { contoh, dimensi, k } = this;
    const terdekat = []; // [jarak, label] terurut, paling banyak k
    for (let i = 0, n = this.label.length; i < n; i++) {
      let jarak = 0;
      const awal = i * dimensi;
      for (let j = 0; j < dimensi; j++) { const s = contoh[awal + j] - z[j]; jarak += s * s; }
      if (terdekat.length < k || jarak < terdekat[terdekat.length - 1][0]) {
        let pos = terdekat.length;
        while (pos > 0 && terdekat[pos - 1][0] > jarak) pos--;
        terdekat.splice(pos, 0, [jarak, this.label[i]]);
        if (terdekat.length > k) terdekat.pop();
      }
    }
    const suara = new Array(this.kelas.length).fill(0);
    for (const [, l] of terdekat) suara[l]++;
    let terbaik = 0; // seperti np.argmax: kalau seri, kelas yang urutannya paling awal
    for (let i = 1; i < suara.length; i++) if (suara[i] > suara[terbaik]) terbaik = i;
    return { label: this.kelas[terbaik], yakin: suara[terbaik] / k };
  }

  /** Daftar tangan (masing-masing 21 x [x,y,z]) -> {label, yakin}. */
  tebak(daftarTangan, rasio, sisi, rasioDataLama) {
    return this.tebakFitur(untukSistem(this.sistem, daftarTangan, rasio, sisi, rasioDataLama));
  }
}
