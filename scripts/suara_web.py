"""Membuat paket suara website: satu suara (Microsoft Andika) untuk SEMUA perangkat.

    & "$HOME\\.venvs\\isyara\\Scripts\\python.exe" scripts\\suara_web.py

Kenapa: suara bawaan browser/HP berbeda-beda. Ada yang membaca huruf "H" sebagai "huruf besar H".
Website karena itu tidak memakai suara perangkat sama sekali, hanya rekaman di web/audio/:
    huruf.bin   huruf A-Z + kata demo (kecil, dimuat di awal)
    kata.bin    kata umum (aset/kata_umum.txt) + suku kata (dimuat di latar belakang)
Kata yang tidak ada di daftar dirangkai dari suku kata oleh web/js/suara.js, jadi suaranya tetap sama.

Format .bin: [4 byte panjang kepala][kepala JSON][data]. Data = IMA ADPCM 4-bit mono (4x lebih kecil
dari WAV); pembacanya +-20 baris di suara.js, jadi tidak bergantung format audio yang didukung browser.
Butuh Windows dengan suara Indonesia (T08). Jalankan ulang hanya kalau daftar kata berubah.
"""
import base64
import json
import os
import struct
import subprocess
import sys
import tempfile
import wave
from pathlib import Path

import _path  # noqa: F401
import numpy as np
from isyara import config, suara

REPO = Path(__file__).resolve().parents[1]
TUJUAN = REPO / "web" / "audio"
HZ = 16000
# Harus sama dengan AWAL / VOKAL / AKHIR di web/js/suara.js (dijaga web/tests/suara.test.mjs).
AWAL = ["", "b", "c", "d", "f", "g", "h", "j", "k", "l", "m", "n", "p", "r", "s", "t", "w", "y", "z", "ng", "ny", "sy"]
VOKAL = ["a", "i", "u", "e", "o"]
# Andika membaca beberapa tulisan sebagai singkatan ("ir" -> "insinyur"), jadi ditulis lain saat dibuat.
EJAAN = {"ir": "irh", "un": "unn", "ugm": "U G M"}
AKHIR = ["", "h", "k", "l", "m", "n", "p", "r", "s", "t", "ng"]

LANGKAH = [7, 8, 9, 10, 11, 12, 13, 14, 16, 17, 19, 21, 23, 25, 28, 31, 34, 37, 41, 45, 50, 55, 60, 66, 73, 80, 88, 97,
           107, 118, 130, 143, 157, 173, 190, 209, 230, 253, 279, 307, 337, 371, 408, 449, 494, 544, 598, 658, 724, 796,
           876, 963, 1060, 1166, 1282, 1411, 1552, 1707, 1878, 2066, 2272, 2499, 2749, 3024, 3327, 3660, 4026, 4428,
           4871, 5358, 5894, 6484, 7132, 7845, 8630, 9493, 10442, 11487, 12635, 13899, 15289, 16818, 18500, 20350,
           22385, 24623, 27086, 29794, 32767]
GESER = [-1, -1, -1, -1, 2, 4, 6, 8]


def daftar_kata() -> list:
    kata = []
    for baris in (REPO / "aset" / "kata_umum.txt").read_text(encoding="utf-8").splitlines():
        if not baris.startswith("#"):
            kata += baris.split()
    return list(dict.fromkeys(kata))


def buat_banyak(teks: list, folder: Path) -> dict:
    """Banyak teks -> WAV dalam SATU proses PowerShell (membuka proses per kata terlalu lama)."""
    siap, ulang = suara._PS.split("$stream = Await", 1)
    ulang = ("$stream = Await" + ulang).replace("$env:ISYARA_TEKS", "$teks").replace("$env:ISYARA_OUT", "$keluar")
    skrip = (siap + "$n = 0\nforeach ($teks in [System.IO.File]::ReadAllLines($env:ISYARA_DAFTAR)) {\n"
             "$keluar = Join-Path $env:ISYARA_FOLDER ('{0:d5}.wav' -f $n); $n++\n" + ulang + "\n}\n")
    daftar = folder / "daftar.txt"
    daftar.write_text("\n".join(teks), encoding="utf-8")
    kode = base64.b64encode(skrip.encode("utf-16-le")).decode("ascii")
    env = dict(os.environ, ISYARA_DAFTAR=str(daftar), ISYARA_FOLDER=str(folder), ISYARA_BAHASA="id-ID")
    h = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-EncodedCommand", kode],
                       env=env, capture_output=True, text=True)
    if h.returncode != 0:
        raise SystemExit(f"[GAGAL] membuat suara: {(h.stderr or h.stdout)[-800:]}")
    return {t: folder / f"{i:05d}.wav" for i, t in enumerate(teks)}


def baca(path: Path) -> np.ndarray:
    """WAV -> sampel yang sudah dibuang heningnya, volumenya disamakan, dan ujungnya dihaluskan."""
    with wave.open(str(path)) as w:
        assert (w.getframerate(), w.getnchannels(), w.getsampwidth()) == (HZ, 1, 2), path
        a = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float64)
    bunyi = np.flatnonzero(np.abs(a) > 200)
    if not len(bunyi):
        raise SystemExit(f"[GAGAL] suara kosong: {path}")
    a = a[max(0, bunyi[0] - HZ // 100): bunyi[-1] + HZ // 50]
    a *= min(24000 / np.abs(a).max(), 4)
    n = min(HZ // 200, len(a) // 2)
    a[:n] *= np.linspace(0, 1, n)
    a[-n:] *= np.linspace(1, 0, n)
    return a.round().astype(int)


def adpcm(sampel) -> bytes:
    """IMA ADPCM: simpan selisih antar-sampel dalam 4 bit. Kebalikannya: bongkar() di web/js/suara.js."""
    tebak, i, kode = 0, 0, []
    for s in sampel.tolist():
        langkah, beda = LANGKAH[i], s - tebak
        k = 8 if beda < 0 else 0
        beda, naik = abs(beda), langkah >> 3
        for bit, bagian in ((4, langkah), (2, langkah >> 1), (1, langkah >> 2)):
            if beda >= bagian:
                k |= bit
                beda -= bagian
                naik += bagian
        tebak = max(-32768, min(32767, tebak - naik if k & 8 else tebak + naik))
        i = max(0, min(88, i + GESER[k & 7]))
        kode.append(k)
    if len(kode) % 2:
        kode.append(0)
    return bytes(a | b << 4 for a, b in zip(kode[::2], kode[1::2]))


def tulis(nama: str, klip: dict):
    """klip: {kunci: sampel}. Kepala: {kunci: [mulai, jumlah byte]}."""
    isi, data = {}, bytearray()
    for kunci, sampel in klip.items():
        b = adpcm(sampel)
        isi[kunci] = [len(data), len(b)]
        data += b
    kepala = json.dumps({"hz": HZ, "klip": isi}, separators=(",", ":")).encode()
    (TUJUAN / nama).write_bytes(struct.pack("<I", len(kepala)) + kepala + data)
    detik = sum(map(len, klip.values())) / HZ
    print(f"{nama}: {len(klip)} klip, {detik:.0f} detik, {(TUJUAN / nama).stat().st_size / 1e6:.2f} MB")


def main():
    TUJUAN.mkdir(parents=True, exist_ok=True)
    huruf = {c: baca(suara.buat_wav(c)) for c in map(chr, range(65, 91))}
    huruf.update({k: baca(suara.buat_wav(k)) for k in config.KATA_SUARA_BAWAAN})
    kata = [k for k in daftar_kata() if k not in huruf]
    suku = [a + v + z for a in AWAL for v in VOKAL for z in AKHIR]
    with tempfile.TemporaryDirectory(prefix="isyara-suara-") as f:
        teks = {t: EJAAN.get(t, t) for t in kata + suku}
        berkas = buat_banyak(list(dict.fromkeys(teks.values())), Path(f))
        klip = {k: baca(berkas[teks[k]]) for k in kata}
        klip.update({f"-{s}": baca(berkas[teks[s]]) for s in suku})  # awalan "-" = suku kata
    tulis("huruf.bin", huruf)
    tulis("kata.bin", klip)


if __name__ == "__main__":
    sys.exit(main())
