"""Penyimpanan dan pembacaan dataset rekaman (CSV landmark mentah).

Satu baris CSV = satu frame: label, penanda, tangan (Left/Right), lalu 63 angka
(x, y, z untuk 21 titik). Disimpan MENTAH; normalisasi dilakukan saat latih.
BISINDO (bisa dua tangan) punya kolom tambahan untuk tangan ke-2: tangan_2 dan x0_2 ... z20_2.
Kalau di frame itu hanya ada 1 tangan, kolom tangan ke-2 dibiarkan kosong.
Lokasi: data/raw/<sistem>/<label>/<penanda>_<YYYYMMDD>_<nnn>.csv
(sistem = sibi atau bisindo, supaya huruf A versi SIBI dan BISINDO tidak tercampur)
"""
import csv
import re
from datetime import date
from pathlib import Path

import numpy as np

from isyara import config

KOLOM_TITIK = [f"{sumbu}{i}" for i in range(21) for sumbu in ("x", "y", "z")]
KOLOM_DASAR = ["label", "penanda", "tangan"] + KOLOM_TITIK
KOLOM_TITIK_2 = [f"{k}_2" for k in KOLOM_TITIK]
# 'rasio' = tinggi/lebar frame kamera saat merekam (mis. 0.5625 untuk 640x360), supaya rekaman dari
# kamera 16:9 dan 4:3 bisa dipakai bersama (fitur.normalisasi). File lama tanpa kolom ini: config.RASIO_DATA_LAMA.
KOLOM = KOLOM_DASAR + ["rasio"]
KOLOM_DUA = KOLOM_DASAR + ["tangan_2"] + KOLOM_TITIK_2 + ["rasio"]  # dipakai BISINDO
SISTEM = ("sibi", "bisindo")
HURUF = [chr(c) for c in range(ord("A"), ord("Z") + 1)]


def cek_penanda(penanda: str) -> str:
    """ID penanda wajib format S01, S02, ... (nama asli tidak boleh masuk data)."""
    if not re.fullmatch(r"S\d{2}", penanda):
        raise ValueError(f"ID penanda harus seperti S01, S02 (dapat '{penanda}')")
    return penanda


def cek_sistem(sistem: str) -> str:
    """Sistem isyarat: sibi atau bisindo (huruf kecil, dipakai sebagai nama folder)."""
    sistem = sistem.strip().lower()
    if sistem not in SISTEM:
        raise ValueError(f"Sistem harus salah satu dari {SISTEM} (dapat '{sistem}')")
    return sistem


def cek_label(label: str) -> str:
    """Label dipakai sebagai nama folder dan teks subtitle: huruf/angka/spasi/strip saja."""
    label = label.strip()
    if not label or not re.fullmatch(r"[\w \-]+", label):
        raise ValueError(f"Label tidak valid: '{label}'")
    return label


def file_berikutnya(folder: Path, penanda: str, tanggal: date | None = None) -> Path:
    """Path CSV baru dengan nomor urut berikutnya, tanpa menimpa file lama."""
    tanggal = tanggal or date.today()
    awalan = f"{penanda}_{tanggal:%Y%m%d}_"
    nomor = [int(p.stem[len(awalan):]) for p in folder.glob(f"{awalan}*.csv")
             if p.stem[len(awalan):].isdigit()]
    return folder / f"{awalan}{max(nomor, default=0) + 1:03d}.csv"


def kolom(sistem: str) -> list:
    """Nama kolom CSV: SIBI satu tangan, BISINDO dua tangan."""
    return KOLOM_DUA if cek_sistem(sistem) == "bisindo" else KOLOM


def _sebagai_daftar(isi) -> list:
    """Satu tangan (array 21x3 atau 'Right') -> [isi]; daftar tangan dibiarkan."""
    if isinstance(isi, str) or np.asarray(isi, dtype=object).ndim == 2:
        return [isi]
    return list(isi)


def simpan(baris_titik: list, label: str, penanda: str, tangan: list,
           sistem: str = "sibi", akar: Path = config.DATA_RAW, rasio: float = config.RASIO_DATA_LAMA) -> Path:
    """Simpan satu sesi rekam. Per frame: array (21, 3) dan 'Left'/'Right' (satu tangan),
    atau daftar berisi 1-2 tangan untuk BISINDO (mis. [kiri, kanan] dan ['Left', 'Right'])."""
    label, penanda, sistem = cek_label(label), cek_penanda(penanda), cek_sistem(sistem)
    if not baris_titik:
        raise ValueError("Tidak ada frame untuk disimpan")
    maks = config.MAKS_TANGAN[sistem]
    # Periksa SEMUA frame dulu, supaya data yang salah tidak meninggalkan file setengah jadi (T20).
    frame = [(_sebagai_daftar(t), _sebagai_daftar(s)) for t, s in zip(baris_titik, tangan)]
    for titik, sisi in frame:
        if not 1 <= len(titik) <= maks or len(titik) != len(sisi):
            raise ValueError(f"{sistem.upper()} menerima 1-{maks} tangan per frame (dapat {len(titik)})")
    folder = akar / sistem / label
    folder.mkdir(parents=True, exist_ok=True)
    path = file_berikutnya(folder, penanda)
    with path.open("w", newline="", encoding="utf-8") as f:
        tulis = csv.writer(f)
        tulis.writerow(kolom(sistem))
        for titik, sisi in frame:
            isi = [label, penanda]
            for i in range(maks):
                if i < len(titik):
                    angka = np.asarray(titik[i], dtype=np.float32).reshape(63)
                    isi += [sisi[i]] + [f"{v:.6f}" for v in angka]
                else:
                    isi += [""] * 64  # tangan ke-2 tidak ada di frame ini
            tulis.writerow(isi + [f"{rasio:.6f}"])
    return path


def tangan_per_baris(df, sistem: str = "sibi") -> list:
    """DataFrame rekaman -> per baris daftar tangan [array (21, 3), ...] (1 atau 2 tangan)."""
    satu = df[KOLOM_TITIK].to_numpy(float).reshape(-1, 21, 3)
    if cek_sistem(sistem) != "bisindo":
        return [[t] for t in satu]
    dua = df[KOLOM_TITIK_2].to_numpy(float).reshape(-1, 21, 3)
    return [[a] if np.isnan(b).any() else [a, b] for a, b in zip(satu, dua)]


def baca_semua(sistem: str = "sibi", akar: Path = config.DATA_RAW):
    """Gabungkan semua CSV satu sistem menjadi satu DataFrame (dipakai latih.py)."""
    import pandas as pd

    files = sorted((akar / cek_sistem(sistem)).glob("*/*.csv"))
    if not files:
        raise FileNotFoundError(f"Belum ada rekaman di {akar / sistem}")
    bagian = []
    for p in files:
        df = pd.read_csv(p)
        df["sesi"] = f"{p.parent.name}/{p.stem}"  # mis. A/S01_20261129_002: sesi rekam asal setiap baris
        if "rasio" not in df:
            df["rasio"] = config.RASIO_DATA_LAMA  # rekaman sebelum 07-12-2026 (webcam 640x360)
        bagian.append(df)
    hasil = pd.concat(bagian, ignore_index=True)
    return hasil[kolom(sistem) + ["sesi"]]


def ringkasan(sistem: str = "sibi", akar: Path = config.DATA_RAW) -> dict:
    """{label: {penanda: jumlah_frame}}, untuk melihat data mana yang masih kurang."""
    hasil: dict = {}
    for p in sorted((akar / cek_sistem(sistem)).glob("*/*.csv")):
        with p.open(encoding="utf-8") as f:
            n = sum(1 for _ in f) - 1
        per_label = hasil.setdefault(p.parent.name, {})
        penanda = p.stem.split("_")[0]
        per_label[penanda] = per_label.get(penanda, 0) + n
    return hasil
