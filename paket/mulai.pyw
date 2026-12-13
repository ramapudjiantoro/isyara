"""Pintu masuk Isyara yang terpasang (target ikon Isyara di Desktop dan Start Menu).

Dijalankan oleh python\\pythonw.exe di folder instalasi (bertanda tangan Python Software
Foundation, jadi tidak diblokir Smart App Control, T25). Tugasnya hanya:
1. Mengisi lokasi folder instalasi (ISYARA_RUMAH) dan folder data (ISYARA_DATA).
2. Membuka program versi yang aktif (aktif.txt -> app\\<versi>\\).
3. Kalau versi itu gagal dibuka, menawarkan kembali ke versi sebelumnya.
"""
import os
import sys
import traceback
from pathlib import Path

RUMAH = Path(__file__).resolve().parent


def baca(nama):
    try:
        return (RUMAH / nama).read_text(encoding="utf-8").strip()
    except OSError:
        return ""


os.environ["ISYARA_RUMAH"] = str(RUMAH)
os.environ["ISYARA_DATA"] = baca("folder_data.txt") or str(Path(os.environ.get("LOCALAPPDATA", Path.home())) / "Isyara")


def catat_gagal(teks):
    log = Path(os.environ["ISYARA_DATA"]) / "log"
    log.mkdir(parents=True, exist_ok=True)
    with open(log / "mulai_gagal.log", "a", encoding="utf-8") as f:
        f.write(teks + "\n")


versi = baca("aktif.txt")
sys.path.insert(0, str(RUMAH / "app" / versi / "src"))
try:
    from isyara import launcher
except Exception:
    catat_gagal(f"Versi {versi} gagal dimuat:\n{traceback.format_exc()}")
    import tkinter as tk
    from tkinter import messagebox
    akar = tk.Tk()
    akar.withdraw()
    sebelumnya = baca("sebelumnya.txt")
    if sebelumnya and sebelumnya != versi and (RUMAH / "app" / sebelumnya).is_dir():
        if messagebox.askyesno("Isyara", f"Isyara versi {versi} gagal dibuka.\n\n"
                               f"Kembali ke versi sebelumnya ({sebelumnya})?"):
            (RUMAH / "aktif.txt").write_text(sebelumnya, encoding="utf-8")
            import subprocess  # Popen (bukan os.execv): aman untuk path yang berisi spasi
            subprocess.Popen([sys.executable, str(Path(__file__).resolve())])
    else:
        messagebox.showerror("Isyara", "Isyara gagal dibuka. Pasang ulang dengan file installer Isyara, "
                             "atau kirim folder log di %LOCALAPPDATA%\\Isyara\\log ke pembuat aplikasi.")
    sys.exit(1)

launcher.main()
