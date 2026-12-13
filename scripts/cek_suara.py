"""Tes suara: buat WAV Bahasa Indonesia lalu putar sampai selesai.

Jalankan:  python scripts/cek_suara.py
Yang diharapkan: terdengar suara Bahasa Indonesia. Pemanggilan kedua jauh lebih cepat karena memakai cache.
"""
import time

import _path  # noqa: F401

from isyara import suara

TEKS = "Halo, ini Isyara. Suara bahasa Indonesia siap."

t0 = time.perf_counter()
path = suara.buat_wav(TEKS)
t1 = time.perf_counter()
suara.buat_wav(TEKS)  # kedua kali: harus dari cache
t2 = time.perf_counter()

print(f"[LULUS] WAV dibuat: {path.name} ({path.stat().st_size // 1024} KB)")
print(f"        pembuatan pertama {t1 - t0:.1f} dtk, dari cache {(t2 - t1) * 1000:.0f} ms")
print("Memutar suara... (dengarkan)")
suara.putar(path, tunggu=True)
print("[LULUS] Suara selesai diputar. Kalau tadi terdengar Bahasa Indonesia, T08 beres.")
