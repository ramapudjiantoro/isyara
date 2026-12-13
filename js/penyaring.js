// Terjemahan 1:1 dari src/isyara/penyaring.py.
// Penyaring: huruf dianggap stabil kalau menang mayoritas dari N frame terakhir (keyakinan >= ambang).
// Perangkai: huruf stabil ditambahkan ke subtitle sekali; pose SPASI/HAPUS menjalankan perintah;
// HAPUS yang ditahan menghapus berulang seperti tombol backspace.

import { perubahanBentuk } from "./fitur.js?v=2b4c8ded88";

/** Apakah tangan sudah DIAM? Sama dengan penyaring.PemantauGerak di Python (T37). */
export class PemantauGerak {
  constructor(batas, jeda = 5) {
    this.batas = batas;
    this.jeda = jeda;
    this.riwayat = [];
  }

  /** bentuk = bentukTangan(...) frame ini, atau [] kalau tidak ada tangan. true = diam. */
  tambah(bentuk) {
    if (!bentuk.length) { this.riwayat = []; return false; }
    this.riwayat.push(bentuk);
    if (this.riwayat.length > this.jeda + 1) this.riwayat.shift();
    if (this.batas === null || this.batas === undefined) return true;
    if (this.riwayat.length <= this.jeda) return false;
    return perubahanBentuk(this.riwayat[0], bentuk) <= this.batas;
  }
}

export class Penyaring {
  constructor(jendela = 10, ambang = 0.7) {
    this.jendela = jendela;
    this.ambang = ambang;
    this.riwayat = [];
  }

  tambah(label, keyakinan = 0) {
    this.riwayat.push(label !== null && label !== undefined && keyakinan >= this.ambang ? label : null);
    if (this.riwayat.length > this.jendela) this.riwayat.shift();
    if (this.riwayat.length < this.jendela) return null;
    const hitung = new Map();
    for (const x of this.riwayat) if (x !== null) hitung.set(x, (hitung.get(x) || 0) + 1);
    if (!hitung.size) return null;
    let huruf = null, jumlah = 0; // seperti Counter.most_common: kalau seri, yang muncul duluan
    for (const [h, n] of hitung) if (n > jumlah) { huruf = h; jumlah = n; }
    return jumlah > Math.floor(this.jendela / 2) ? huruf : null;
  }
}

export class Perangkai {
  constructor({ panjangMaks = 200, jedaMin = 5, teksKata = {}, labelSpasi = "SPASI", labelHapus = "HAPUS",
    hapusTunda = 1.0, hapusJeda = 0.5 } = {}) { // sama dengan config.HAPUS_ULANG_* (T38)
    Object.assign(this, { panjangMaks, jedaMin, teksKata, labelSpasi, labelHapus, hapusTunda, hapusJeda });
    this.potongan = [];
    this.terakhir = null;
    this.kosong = 0;
    this.hapusBerikut = 0;
  }

  get teks() { return this.potongan.join(""); }

  _tambah(p) {
    this.potongan.push(p);
    while (this.teks.length > this.panjangMaks && this.potongan.length > 1) this.potongan.shift();
  }

  /** Label stabil 1 frame -> kejadian {jenis, teks} atau null. waktu dalam detik. */
  tambah(stabil, waktu = performance.now() / 1000) {
    if (stabil === null || stabil === undefined) {
      this.kosong += 1;
      if (this.kosong >= this.jedaMin) this.terakhir = null;
      return null;
    }
    this.kosong = 0;
    if (stabil === this.terakhir) {
      if (stabil === this.labelHapus && waktu >= this.hapusBerikut) {
        this.hapusBerikut = waktu + this.hapusJeda;
        return this.hapus();
      }
      return null;
    }
    this.terakhir = stabil;
    if (stabil === this.labelSpasi) return this.spasi();
    if (stabil === this.labelHapus) {
      this.hapusBerikut = waktu + this.hapusTunda;
      return this.hapus();
    }
    if (stabil in this.teksKata) return this.kata(this.teksKata[stabil]);
    this._tambah(stabil);
    return { jenis: "huruf", teks: stabil };
  }

  kata(kata) {
    if (this.teks && !this.teks.endsWith(" ")) this._tambah(" ");
    this._tambah(kata + " ");
    return { jenis: "kata", teks: kata };
  }

  spasi() {
    if (!this.teks || this.teks.endsWith(" ")) return null;
    const kata = this.teks.split(" ").pop();
    this._tambah(" ");
    return { jenis: "spasi", teks: kata };
  }

  hapus() {
    if (!this.potongan.length) return null;
    return { jenis: "hapus", teks: this.potongan.pop() };
  }

  bersihkan() {
    this.potongan = [];
    this.terakhir = null;
    this.kosong = 0;
    this.hapusBerikut = 0;
  }
}
