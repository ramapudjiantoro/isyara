"""Latih model pengenal isyarat, uji akurasinya dengan jujur, lalu simpan.

Jalankan:  python scripts/latih.py              (default SIBI)
           python scripts/latih.py --sistem bisindo

Logikanya ada di src/isyara/pelatih.py (dipakai juga oleh tombol "Latih Ulang" di aplikasi):
1. Baca semua rekaman di data/raw/<sistem>/.
2. UJI dulu: data dibagi per orang (atau per sesi kalau baru 1 orang);
   kelompok uji tidak pernah ikut dilatih. Hasil: akurasi, isyarat terlemah, yang tertukar.
3. Latih model final dari SEMUA data, simpan ke models/<sistem>.joblib (model lama dicadangkan
   ke models/cadangan/).
4. Catat hasil ke docs/04-eksperimen.md.
"""
import argparse

import _path  # noqa: F401

from isyara import dataset, kosakata, pelatih


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--sistem", default="sibi")
    args = p.parse_args()
    sistem = dataset.cek_sistem(args.sistem)
    try:
        hasil = pelatih.latih(sistem)
    except pelatih.KurangData as e:
        raise SystemExit(str(e))
    print()
    for baris in pelatih.ringkas(hasil, kosakata.peta_teks(sistem)):
        print(baris)
    pelatih.simpan(hasil)
    print("Hasil dicatat di docs/04-eksperimen.md")


if __name__ == "__main__":
    main()
