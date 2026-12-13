"""Lingkungan aplikasi: lokasi folder, data bawaan, pengaturan, dan log.

Dua cara Isyara dijalankan:
- PENGEMBANG (laptop Rama): program dan data sama-sama di folder repo.
- TERPASANG (laptop tim, lewat installer): launcher mengisi variabel lingkungan
    ISYARA_RUMAH = folder instalasi (python/, app/<versi>/, mulai.pyw, rilis.json)
    ISYARA_DATA  = folder data pengguna (%LOCALAPPDATA%\\Isyara)
  Program bisa diganti versi baru tanpa menyentuh data pengguna.
"""
import json
import logging
import os
import shutil
import sys
from logging.handlers import RotatingFileHandler
from pathlib import Path

from isyara import __version__, config

PROGRAM = config.ROOT                      # app/<versi>/ (terpasang) atau repo/ (pengembang)
BAWAAN = PROGRAM / "bawaan"                # data awal yang ikut paket (rekaman, model, suara)
RUMAH = Path(os.environ["ISYARA_RUMAH"]) if os.environ.get("ISYARA_RUMAH") else None
PENANDA_BAWAAN = config.DATA / "bawaan_sudah_disalin.json"
PENGATURAN = config.DATA / "pengaturan.json"
VERSI = __version__

PENGATURAN_AWAL = {"kamera": config.KAMERA_DEFAULT, "suara": True, "layar_penuh": False,
                   "sistem": "sibi", "penanda": "S01", "sesi": 3}


def terpasang() -> bool:
    return RUMAH is not None


def python_tanpa_konsol() -> str:
    """pythonw.exe (tanpa jendela hitam) kalau ada di sebelah python yang sedang jalan."""
    exe = Path(sys.executable)
    w = exe.with_name("pythonw.exe")
    return str(w if w.is_file() else exe)


def siapkan_data() -> list:
    """Saat pertama kali jalan: salin data bawaan (rekaman, model, suara) ke folder data.

    Rekaman dan model disalin SEKALI saja (ditandai file bawaan_sudah_disalin.json), supaya rekaman
    yang sengaja diarsipkan pengguna tidak muncul lagi. Suara (audio/) selalu dilengkapi yang belum ada.
    Tidak pernah menimpa file pengguna. Kembalikan daftar folder yang disalin.
    """
    if not BAWAAN.is_dir() or BAWAAN.resolve() == config.DATA.resolve():
        return []
    disalin = []
    bagian = ["audio"] if PENANDA_BAWAAN.is_file() else ["data/raw", "models", "audio"]
    for nama in bagian:
        asal, tujuan = BAWAAN / nama, config.DATA / nama
        if not asal.is_dir():
            continue
        for f in asal.rglob("*"):
            target = tujuan / f.relative_to(asal)
            if f.is_file() and not target.exists():
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(f, target)
        disalin.append(nama)
    if not PENANDA_BAWAAN.is_file():
        PENANDA_BAWAAN.parent.mkdir(parents=True, exist_ok=True)
        PENANDA_BAWAAN.write_text(json.dumps({"versi": VERSI, "bagian": disalin}), encoding="utf-8")
    return disalin


def muat_pengaturan() -> dict:
    data = dict(PENGATURAN_AWAL)
    try:
        data.update(json.loads(PENGATURAN.read_text(encoding="utf-8")))
    except (OSError, ValueError):
        pass
    return data


def simpan_pengaturan(data: dict) -> None:
    PENGATURAN.parent.mkdir(parents=True, exist_ok=True)
    sementara = PENGATURAN.with_suffix(".tmp")
    sementara.write_text(json.dumps(data, indent=2), encoding="utf-8")
    sementara.replace(PENGATURAN)


def siapkan_log(nama: str = "launcher") -> logging.Logger:
    config.LOG.mkdir(parents=True, exist_ok=True)
    log = logging.getLogger("isyara")
    if not log.handlers:
        h = RotatingFileHandler(config.LOG / f"{nama}.log", maxBytes=1_000_000, backupCount=3, encoding="utf-8")
        h.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
        log.addHandler(h)
        log.setLevel(logging.INFO)
    return log


def folder_desktop() -> Path:
    """Folder Desktop yang sebenarnya (bisa dipindah OneDrive), untuk menaruh file laporan."""
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER,
                            r"Software\Microsoft\Windows\CurrentVersion\Explorer\User Shell Folders") as k:
            path = Path(os.path.expandvars(winreg.QueryValueEx(k, "Desktop")[0]))
        if path.is_dir():
            return path
    except OSError:
        pass
    return Path.home() / "Desktop"


def info_sistem() -> dict:
    """Ringkasan laptop untuk laporan masalah (tanpa data pribadi)."""
    import platform
    info = {"isyara": VERSI, "terpasang": terpasang(), "python": sys.version.split()[0],
            "windows": platform.platform(), "prosesor": platform.processor()}
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"SYSTEM\CurrentControlSet\Control\CI\Policy") as k:
            info["smart_app_control"] = {0: "mati", 1: "aktif", 2: "evaluasi"}.get(
                winreg.QueryValueEx(k, "VerifiedAndReputablePolicyState")[0], "?")
    except OSError:
        info["smart_app_control"] = "tidak diketahui"
    try:
        info["ruang_kosong_gb"] = round(shutil.disk_usage(config.DATA).free / 1e9, 1)
    except OSError:
        pass
    return info
