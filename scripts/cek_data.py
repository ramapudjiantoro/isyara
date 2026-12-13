"""Cek kualitas data rekaman sebelum melatih model.

Jalankan:  python scripts/cek_data.py            (default SIBI)
           python scripts/cek_data.py --sistem bisindo

Yang dicek:
1. Integritas: setiap sesi 100 frame, label cocok dengan folder, tidak ada angka kosong.
2. Tangan: label Left/Right konsisten per huruf.
3. Sesi mencurigakan: sesi yang bentuknya lebih mirip huruf LAIN daripada sesi huruf sendiri
   (tanda salah rekam, atau huruf yang memang sulit dibaca kamera).
4. Estimasi akurasi awal dengan model yang sama seperti latih.py (model.evaluasi):
   latih dari sebagian sesi/orang, uji di sisanya, bergantian.
   Kalau baru 1 orang, angka ini masih optimis. Akurasi sebenarnya diukur ke orang lain.
"""
import argparse
from collections import Counter

import _path  # noqa: F401
import numpy as np

from isyara import dataset, model


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--sistem", default="sibi")
    args = p.parse_args()
    sistem = dataset.cek_sistem(args.sistem)
    df = dataset.baca_semua(sistem)
    X = model.siapkan_X(df, sistem)  # fitur yang sama persis dengan yang dipakai model
    y, sesi = df.label.to_numpy(), df.sesi.to_numpy()

    print(f"=== Cek data {sistem.upper()} ===")
    per_sesi = df.groupby("sesi").size()
    kurang = per_sesi[per_sesi < 100]
    # Kolom tangan ke-2 BISINDO memang kosong untuk frame satu tangan, jadi tidak dihitung.
    kosong = int(df[dataset.KOLOM].isna().sum().sum())
    print(f"1) {df.sesi.nunique()} sesi, {len(df)} frame, {df.label.nunique()} huruf, "
          f"{df.penanda.nunique()} penanda ({', '.join(sorted(df.penanda.unique()))}). "
          f"Sesi < 100 frame: {list(kurang.index) or 'tidak ada'}. Angka kosong: {kosong}")

    if sistem == "bisindo":
        dua = df.assign(n=model.jumlah_tangan(df)).groupby("label").n.agg(lambda v: (v == 2).mean())
        print("2) Jumlah tangan per huruf (porsi frame 2 tangan): "
              + ", ".join(f"{l} {v:.0%}" for l, v in dua.items()))
        satu = [l for l, v in dua.items() if 0.1 < v < 0.5]
        hilang = [l for l, v in dua.items() if 0.5 <= v < 0.9]
        if hilang:
            print(f"   PERHATIAN: {', '.join(hilang)} (dua tangan) sering kehilangan satu tangan. Tambah rekaman "
                  "dengan kedua tangan terlihat jelas.")
        if satu:
            print(f"   PERHATIAN: {', '.join(satu)} (satu tangan) sering terbaca dua tangan. Pastikan tangan "
                  "satunya di luar layar.")
    else:
        kanan = df.groupby("label").tangan.agg(lambda v: (v == "Right").mean())
        campur = {k: round(v, 2) for k, v in kanan.items() if 0.05 < v < 0.95}
        print(f"2) Tangan: {kanan.mean():.0%} frame Right. Huruf dengan tangan campur: {campur or 'tidak ada'}")

    pusat = {(l, ss): X[(y == l) & (sesi == ss)].mean(0) for l, ss in set(zip(y, sesi))}
    curiga = []
    for (l, ss), c in sorted(pusat.items()):
        sendiri = [np.linalg.norm(c - v) for (m, t), v in pusat.items() if m == l and t != ss]
        if not sendiri:
            continue
        jarak, mirip = min((np.linalg.norm(c - v), m) for (m, t), v in pusat.items() if m != l)
        if jarak < np.mean(sendiri):
            curiga.append(f"   {l} ({ss}) lebih mirip {mirip}")
    print(f"3) Sesi mencurigakan: {len(curiga)}")
    print("\n".join(curiga) if curiga else "   tidak ada")

    hasil = model.evaluasi(df, sistem)
    print(f"4) Estimasi akurasi (model Isyara, {hasil['jenis_uji']}): {hasil['akurasi']:.1%}")
    if hasil["tertukar"]:
        print("   Tertukar terbanyak: " + ", ".join(f"{a}->{b} ({n})" for (a, b), n in hasil["tertukar"][:6]))

if __name__ == "__main__":
    main()
