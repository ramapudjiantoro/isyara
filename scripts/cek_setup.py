"""Cek setup laptop: versi Python, library, MediaPipe, kamera, dan suara.

Jalankan:  python scripts/cek_setup.py [--kamera 0]
Semua baris harus [LULUS]. Kalau ada [GAGAL], cari kodenya (T01, T02, dst.) di ARCHIVE.md → Troubleshooting.
"""
import argparse
import importlib
import sys

import _path  # noqa: F401

hasil = []


def cek(nama, fungsi):
    try:
        info = fungsi()
        hasil.append(True)
        print(f"[LULUS] {nama}" + (f": {info}" if info else ""))
    except Exception as e:  # sengaja ditangkap semua: ini laporan, bukan logika aplikasi
        hasil.append(False)
        print(f"[GAGAL] {nama}: {e}")


def cek_python():
    v = sys.version_info
    if (v.major, v.minor) != (3, 11):
        raise RuntimeError(f"Python {v.major}.{v.minor} terdeteksi, butuh 3.11 (T01)")
    return sys.version.split()[0]


def cek_library():
    versi = {}
    for nama, modul in [("mediapipe", "mediapipe"), ("opencv", "cv2"), ("numpy", "numpy"),
                        ("scikit-learn", "sklearn"), ("pandas", "pandas")]:
        versi[nama] = getattr(importlib.import_module(modul), "__version__", "ok")
    import numpy
    if int(numpy.__version__.split(".")[0]) >= 2:
        raise RuntimeError(f"numpy {numpy.__version__} terlalu baru (T05)")
    return ", ".join(f"{k} {v}" for k, v in versi.items())


def cek_mediapipe():
    import mediapipe as mp
    import numpy as np
    with mp.solutions.hands.Hands(max_num_hands=1) as hands:
        hands.process(np.zeros((480, 640, 3), dtype=np.uint8))
    return "model deteksi tangan bisa dimuat"


def cek_fitur():
    import numpy as np
    from isyara.fitur import normalisasi
    out = normalisasi(np.random.default_rng(0).random((21, 3)))
    if out.shape != (63,):
        raise RuntimeError(f"ukuran fitur salah: {out.shape}")
    return "normalisasi OK"


def cek_kamera(indeks):
    from isyara.kamera import buka_kamera
    cap = buka_kamera(indeks)
    ok, frame = cap.read()
    cap.release()
    if not ok or frame is None:
        raise RuntimeError("kamera terbuka tapi tidak mengirim gambar (T06)")
    if frame.mean() < 5:
        raise RuntimeError("gambar hitam pekat: penutup kamera? kamera dipakai aplikasi lain? (T06)")
    return f"kamera {indeks}, resolusi {frame.shape[1]}x{frame.shape[0]}"


def cek_suara():
    import tempfile
    from pathlib import Path
    from isyara import suara
    with tempfile.TemporaryDirectory() as tmp:
        path = suara.buat_wav("tes suara", folder=Path(tmp))
        ukuran = path.stat().st_size
    return f"suara Indonesia (Andika) bisa dibuat, WAV {ukuran // 1024} KB. Untuk mendengar: scripts/cek_suara.py"


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--kamera", type=int, default=0)
    args = p.parse_args()

    cek("Versi Python", cek_python)
    cek("Library terpasang", cek_library)
    cek("MediaPipe", cek_mediapipe)
    cek("Fitur (kode proyek)", cek_fitur)
    cek("Kamera", lambda: cek_kamera(args.kamera))
    cek("Suara (TTS)", cek_suara)

    print()
    if all(hasil):
        print(f"SEMUA LULUS ({len(hasil)}/{len(hasil)}). Lanjut: python scripts/cek_kamera.py")
    else:
        print(f"{hasil.count(False)} GAGAL dari {len(hasil)}. Kirim output ini ke Claude.")
        sys.exit(1)


if __name__ == "__main__":
    main()
