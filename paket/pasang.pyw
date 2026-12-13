"""Installer (dan uninstaller) Isyara. Tanpa exe buatan sendiri, tanpa hak admin.

Dijalankan lewat "Pasang Isyara.cmd" di folder hasil ekstrak ZIP:
    isyara\\python\\pythonw.exe isyara\\pasang.pyw

Yang dilakukan:
1. Salin program ke %LOCALAPPDATA%\\Programs\\Isyara (folder instalasi, tidak tersinkron OneDrive).
   Data pengguna terpisah di %LOCALAPPDATA%\\Isyara dan TIDAK pernah ditimpa.
2. Buang tanda "diunduh dari internet" (Mark of the Web) dari file yang disalin, supaya ikon
   Isyara tidak diblokir Smart App Control (T25).
3. Buat ikon Isyara di Desktop dan Start Menu, dan daftarkan di Settings > Apps (bisa di-uninstall).

Opsi (untuk pengujian & dukungan jarak jauh):
    --otomatis            tanpa dialog (semua dijawab "ya", tidak membuka Isyara setelahnya)
    --tujuan DIR          folder instalasi lain       --data DIR   folder data lain
    --folder-ikon DIR     taruh ikon di DIR saja (tidak di Desktop/Start Menu, tidak mendaftar di Apps)
    --hapus               uninstall (data pengguna disimpan, kecuali dipilih ikut dihapus)
"""
import argparse
import ctypes
import json
import os
import queue
import shutil
import subprocess
import sys
import threading
import time
import tkinter as tk
import zipfile
from pathlib import Path
from tkinter import messagebox, ttk

SUMBER = Path(__file__).resolve().parent          # folder isyara\ hasil ekstrak (atau folder instalasi)
LOCAL = Path(os.environ.get("LOCALAPPDATA", Path.home() / "AppData" / "Local"))
TANPA_JENDELA = getattr(subprocess, "CREATE_NO_WINDOW", 0)
KUNCI_UNINSTALL = r"Software\Microsoft\Windows\CurrentVersion\Uninstall\Isyara"
HURUF, HURUF_BESAR = ("Segoe UI", 11), ("Segoe UI Semibold", 15)


def baca(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8").strip()
    except OSError:
        return ""


def isyara_sedang_terbuka() -> bool:
    """Menu Isyara memegang mutex bernama ini selama terbuka (lihat launcher.sudah_terbuka)."""
    h = ctypes.windll.kernel32.OpenMutexW(0x00100000, False, "Local\\IsyaraLauncher")  # SYNCHRONIZE
    if h:
        ctypes.windll.kernel32.CloseHandle(h)
        return True
    return False


def folder_desktop() -> Path:
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER,
                            r"Software\Microsoft\Windows\CurrentVersion\Explorer\User Shell Folders") as k:
            p = Path(os.path.expandvars(winreg.QueryValueEx(k, "Desktop")[0]))
            if p.is_dir():
                return p
    except OSError:
        pass
    return Path.home() / "Desktop"


def folder_start_menu() -> Path:
    return Path(os.environ.get("APPDATA", Path.home() / "AppData" / "Roaming")) / "Microsoft" / "Windows" / \
        "Start Menu" / "Programs"


def buang_tanda_internet(folder: Path) -> int:
    """Hapus stream Zone.Identifier (Mark of the Web) dari semua file. Kembalikan jumlahnya."""
    n = 0
    for akar, _, files in os.walk(folder):
        for f in files:
            try:
                os.remove(os.path.join(akar, f) + ":Zone.Identifier")
                n += 1
            except OSError:
                pass
    return n


def salin_folder(asal: Path, tujuan: Path, kemajuan, total: int, sudah: list):
    for akar, folder, files in os.walk(asal):
        target = tujuan / Path(akar).relative_to(asal)
        target.mkdir(parents=True, exist_ok=True)
        for f in files:
            shutil.copy2(os.path.join(akar, f), target / f)
            sudah[0] += 1
            if sudah[0] % 200 == 0:
                kemajuan(100 * sudah[0] / total)


def hitung_file(*folder) -> int:
    return sum(len(files) for f in folder for _, _, files in os.walk(f))


def buat_ikon(path_lnk: Path, rumah: Path):
    """Shortcut ke pythonw.exe mulai.pyw, lewat PowerShell (WScript.Shell). Tanpa library tambahan."""
    path_lnk.parent.mkdir(parents=True, exist_ok=True)
    perintah = ("$s=(New-Object -ComObject WScript.Shell).CreateShortcut($env:IS_LNK);"
                "$s.TargetPath=$env:IS_TARGET;$s.Arguments=$env:IS_ARG;$s.WorkingDirectory=$env:IS_RUMAH;"
                "$s.IconLocation=$env:IS_IKON;$s.Description='Isyara: pengenal bahasa isyarat';$s.Save()")
    env = dict(os.environ, IS_LNK=str(path_lnk), IS_TARGET=str(rumah / "python" / "pythonw.exe"),
               IS_ARG=f'"{rumah / "mulai.pyw"}"', IS_RUMAH=str(rumah), IS_IKON=str(rumah / "isyara.ico"))
    hasil = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", perintah], env=env,
                           capture_output=True, text=True, timeout=60, creationflags=TANPA_JENDELA)
    if hasil.returncode != 0 or not path_lnk.is_file():
        raise RuntimeError(f"Gagal membuat ikon {path_lnk.name}: {hasil.stderr.strip()[-300:]}")


def daftar_di_apps(rumah: Path, versi: str):
    import winreg
    ukuran = sum(f.stat().st_size for f in rumah.rglob("*") if f.is_file()) // 1024
    pythonw = rumah / "python" / "pythonw.exe"
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER, KUNCI_UNINSTALL) as k:
        for nama, nilai in [("DisplayName", "Isyara"), ("DisplayVersion", versi), ("Publisher", "Isyara"),
                            ("InstallLocation", str(rumah)), ("DisplayIcon", str(rumah / "isyara.ico")),
                            ("UninstallString", f'"{pythonw}" "{rumah / "pasang.pyw"}" --hapus')]:
            winreg.SetValueEx(k, nama, 0, winreg.REG_SZ, nilai)
        winreg.SetValueEx(k, "EstimatedSize", 0, winreg.REG_DWORD, ukuran)
        winreg.SetValueEx(k, "NoModify", 0, winreg.REG_DWORD, 1)
        winreg.SetValueEx(k, "NoRepair", 0, winreg.REG_DWORD, 1)


def ekstrak_muatan(muatan: Path, py_baru: Path, app_baru: Path, versi: str, kemajuan, total: int, sudah: list):
    """muatan.zip: python/... -> py_baru, app/<versi>/... -> app_baru. Diekstrak Python (cepat, dan file
    hasil ekstrak Python tidak membawa tanda unduhan internet)."""
    awalan_app = f"app/{versi}/"
    with zipfile.ZipFile(muatan) as z:
        for info in z.infolist():
            if info.is_dir():
                continue
            if info.filename.startswith("python/"):
                target = py_baru / info.filename[len("python/"):]
            elif info.filename.startswith(awalan_app):
                target = app_baru / info.filename[len(awalan_app):]
            else:
                continue
            target.parent.mkdir(parents=True, exist_ok=True)
            with z.open(info) as sumber, open(target, "wb") as f:
                shutil.copyfileobj(sumber, f)
            sudah[0] += 1
            if sudah[0] % 200 == 0:
                kemajuan(100 * sudah[0] / total)


def pasang(rumah: Path, data: Path, folder_ikon, kemajuan, kabar) -> str:
    """Salin dari SUMBER ke rumah. Kembalikan versi yang dipasang."""
    versi = baca(SUMBER / "aktif.txt")
    muatan = SUMBER / "muatan.zip"
    if not versi or not muatan.is_file() or not (SUMBER / "python" / "pythonw.exe").is_file():
        raise RuntimeError("Isi paket tidak lengkap. Ekstrak ulang file ZIP Isyara, lalu coba lagi.")
    if rumah.resolve() == SUMBER.resolve():
        raise RuntimeError("Installer dijalankan dari folder instalasi. Jalankan dari folder hasil ekstrak ZIP.")
    rumah.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(muatan) as z:
        total = hitung_file(SUMBER / "python") + sum(1 for i in z.infolist() if not i.is_dir())
    sudah = [0]

    kabar("Menyalin Python, library, dan program Isyara...")
    py_baru, py_lama = rumah / "python.baru", rumah / "python.lama"
    (rumah / "app").mkdir(exist_ok=True)
    app_baru, app_tujuan = rumah / "app" / f"{versi}.baru", rumah / "app" / versi
    for p in (py_baru, py_lama, app_baru):
        shutil.rmtree(p, ignore_errors=True)
    salin_folder(SUMBER / "python", py_baru, kemajuan, total, sudah)
    ekstrak_muatan(muatan, py_baru, app_baru, versi, kemajuan, total, sudah)
    if (rumah / "python").exists():
        (rumah / "python").rename(py_lama)
    py_baru.rename(rumah / "python")
    shutil.rmtree(py_lama, ignore_errors=True)
    shutil.rmtree(app_tujuan, ignore_errors=True)
    app_baru.rename(app_tujuan)
    for nama in ("mulai.pyw", "pasang.pyw", "runtime.json", "rilis.json", "isyara.ico"):
        if (SUMBER / nama).is_file():
            shutil.copy2(SUMBER / nama, rumah / nama)

    kabar("Merapikan izin file...")
    buang_tanda_internet(rumah)
    lama = baca(rumah / "aktif.txt")
    if lama and lama != versi:
        (rumah / "sebelumnya.txt").write_text(lama, encoding="utf-8")
    (rumah / "aktif.txt").write_text(versi, encoding="utf-8")
    simpan = {versi, baca(rumah / "sebelumnya.txt")}
    for p in (rumah / "app").iterdir():
        if p.is_dir() and p.name not in simpan:
            shutil.rmtree(p, ignore_errors=True)
    data.mkdir(parents=True, exist_ok=True)
    if str(data) != str(LOCAL / "Isyara"):  # folder data tidak standar: catat untuk mulai.pyw
        (rumah / "folder_data.txt").write_text(str(data), encoding="utf-8")

    kabar("Menyiapkan Isyara supaya cepat dibuka (±30 detik)...")
    if not pemanasan(rumah, data, versi):
        catat("Pemanasan gagal (tidak fatal): pembukaan pertama Isyara akan lebih lambat.")

    kabar("Membuat ikon Isyara...")
    if folder_ikon:
        buat_ikon(Path(folder_ikon) / "Isyara.lnk", rumah)
    else:
        buat_ikon(folder_desktop() / "Isyara.lnk", rumah)
        buat_ikon(folder_start_menu() / "Isyara.lnk", rumah)
        daftar_di_apps(rumah, versi)
    kemajuan(100)
    return versi


# Dijalankan oleh Python hasil pasang: membaca semua library berat + program Isyara SEKALI.
# Pembukaan pertama setelah dipasang terukur 9 dtk (menu) + 11 dtk (kamera), karena file baru dibaca dan
# dipindai Windows Defender untuk pertama kali. Setelah pemanasan: ±2 + ±4 dtk (syarat demo 30 detik).
KODE_PEMANASAN = (
    "import sys; sys.path.insert(0, sys.argv[1]);"
    "import numpy, cv2, mediapipe as mp, pandas, joblib, tkinter;"
    "import sklearn.neighbors, sklearn.pipeline, sklearn.decomposition, sklearn.preprocessing;"
    "from isyara import launcher, model, fitur, penyaring, kamera, suara, tombol;"
    "mp.solutions.hands.Hands(max_num_hands=2).close();"
    "[model.muat(s) for s in ('sibi', 'bisindo') if model.path_model(s).is_file()]"
)


def pemanasan(rumah: Path, data: Path, versi: str) -> bool:
    """Gagal pun tidak apa-apa: Isyara tetap terpasang, hanya pembukaan pertama yang lebih lambat."""
    env = dict(os.environ, PYTHONPATH="", PYTHONHOME="", ISYARA_RUMAH=str(rumah), ISYARA_DATA=str(data))
    try:
        hasil = subprocess.run([str(rumah / "python" / "python.exe"), "-c", KODE_PEMANASAN,
                                str(rumah / "app" / versi / "src")], env=env, capture_output=True,
                               timeout=300, creationflags=TANPA_JENDELA)
        return hasil.returncode == 0
    except (OSError, subprocess.SubprocessError):
        return False


def hapus(rumah: Path, data: Path, ikut_data: bool, folder_ikon):
    """Uninstall: ikon, pendaftaran Apps, folder program (dihapus setelah proses ini selesai)."""
    if folder_ikon:
        (Path(folder_ikon) / "Isyara.lnk").unlink(missing_ok=True)
    else:
        for f in (folder_desktop() / "Isyara.lnk", folder_start_menu() / "Isyara.lnk"):
            f.unlink(missing_ok=True)
        try:
            import winreg
            winreg.DeleteKey(winreg.HKEY_CURRENT_USER, KUNCI_UNINSTALL)
        except OSError:
            pass
    sasaran = [rumah] + ([data] if ikut_data else [])
    # pythonw.exe yang sedang menjalankan file ini ada di dalam folder program, jadi tidak bisa menghapus
    # dirinya sendiri. Penghapusan diserahkan ke cmd yang menunggu 3 detik sampai proses ini selesai.
    perintah = "ping 127.0.0.1 -n 4 > nul & " + " & ".join(f'rmdir /s /q "{p}"' for p in sasaran)
    # Baris perintah ditulis utuh (bukan list): cmd /c "..." membuang kutip luar dan membaca kutip path di dalamnya.
    subprocess.Popen(f'cmd /c "{perintah}"', creationflags=TANPA_JENDELA, cwd=str(Path.home()))


class Jendela:
    def __init__(self, args, rumah, data):
        self.args, self.rumah, self.data = args, rumah, data
        self.akar = tk.Tk()
        self.akar.title("Pasang Isyara")
        try:
            self.akar.iconbitmap(str(SUMBER / "isyara.ico"))
        except tk.TclError:
            pass
        self.akar.resizable(False, False)
        self.akar.configure(padx=26, pady=20)
        versi = baca(SUMBER / "aktif.txt")
        lama = baca(rumah / "aktif.txt")
        tk.Label(self.akar, text=f"Pasang Isyara {versi}", font=HURUF_BESAR).pack(anchor="w")
        if lama:
            teks = (f"Isyara versi {lama} sudah terpasang di laptop ini dan akan diganti dengan versi {versi}.\n"
                    "Rekaman, model, dan kata buatanmu tetap aman.")
        else:
            teks = ("Isyara akan dipasang di laptop ini (±1-3 menit). Tidak butuh internet dan tidak butuh "
                    "hak admin. Setelah selesai, ikon Isyara muncul di Desktop.")
        tk.Label(self.akar, text=teks, font=HURUF, wraplength=440, justify="left").pack(anchor="w", pady=(8, 14))
        self.pesan = tk.Label(self.akar, text="", font=HURUF, fg="#1a5fb4")
        self.pesan.pack(anchor="w")
        self.bar = ttk.Progressbar(self.akar, length=440, maximum=100)
        self.bar.pack(pady=(4, 14))
        bawah = tk.Frame(self.akar)
        bawah.pack()
        self.t_pasang = tk.Button(bawah, text="Pasang", command=self.mulai, bg="#1e8e3e", fg="white",
                                  font=HURUF_BESAR, relief="flat", padx=26, pady=6, cursor="hand2")
        self.t_pasang.pack(side="left", padx=6)
        self.t_batal = tk.Button(bawah, text="Batal", command=self.akar.destroy, bg="#5e5e5e", fg="white",
                                 font=HURUF_BESAR, relief="flat", padx=26, pady=6, cursor="hand2")
        self.t_batal.pack(side="left", padx=6)
        self.q = queue.Queue()
        self.akar.update_idletasks()
        x = (self.akar.winfo_screenwidth() - self.akar.winfo_width()) // 2
        y = (self.akar.winfo_screenheight() - self.akar.winfo_height()) // 3
        self.akar.geometry(f"+{x}+{y}")

    def mulai(self):
        while isyara_sedang_terbuka():
            if not messagebox.askretrycancel("Pasang Isyara", "Isyara sedang terbuka. Tutup dulu jendela Isyara, "
                                             "lalu klik Retry.", parent=self.akar):
                return
        self.t_pasang.config(state="disabled")
        self.t_batal.config(state="disabled")
        self.akar.protocol("WM_DELETE_WINDOW", lambda: None)

        def kerja():
            try:
                versi = pasang(self.rumah, self.data, self.args.folder_ikon,
                               lambda p: self.q.put(("bar", p)), lambda t: self.q.put(("pesan", t)))
                self.q.put(("selesai", versi))
            except Exception as e:  # ditampilkan ke pengguna, detail ke file log
                catat(f"GAGAL: {e!r}")
                self.q.put(("gagal", e))

        threading.Thread(target=kerja, daemon=True).start()
        self.akar.after(100, self.cek)

    def cek(self):
        try:
            while True:
                jenis, isi = self.q.get_nowait()
                if jenis == "bar":
                    self.bar["value"] = isi
                elif jenis == "pesan":
                    self.pesan.config(text=isi)
                elif jenis == "gagal":
                    messagebox.showerror("Pasang Isyara", f"Pemasangan gagal:\n{isi}", parent=self.akar)
                    self.akar.destroy()
                    return
                else:
                    if messagebox.askyesno("Pasang Isyara", f"Isyara {isi} berhasil dipasang!\n\nIkon Isyara sudah "
                                           "ada di Desktop dan Start Menu. Buka Isyara sekarang?", parent=self.akar):
                        buka_isyara(self.rumah)
                    self.akar.destroy()
                    return
        except queue.Empty:
            self.akar.after(100, self.cek)


def buka_isyara(rumah: Path):
    subprocess.Popen([str(rumah / "python" / "pythonw.exe"), str(rumah / "mulai.pyw")], cwd=str(rumah))


def catat(teks: str):
    try:
        log = LOCAL / "Isyara" / "log"
        log.mkdir(parents=True, exist_ok=True)
        with open(log / "pasang.log", "a", encoding="utf-8") as f:
            f.write(f"{time.strftime('%Y-%m-%d %H:%M:%S')} {teks}\n")
    except OSError:
        pass


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--otomatis", action="store_true")
    p.add_argument("--tujuan")
    p.add_argument("--data")
    p.add_argument("--folder-ikon")
    p.add_argument("--hapus", action="store_true")
    p.add_argument("--ikut-data", action="store_true", help="(dengan --hapus --otomatis) hapus juga data pengguna")
    args = p.parse_args()
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        pass
    rumah = Path(args.tujuan) if args.tujuan else (SUMBER if args.hapus else LOCAL / "Programs" / "Isyara")
    data = Path(args.data) if args.data else Path(baca(rumah / "folder_data.txt") or LOCAL / "Isyara")
    catat(f"mulai {'hapus' if args.hapus else 'pasang'}: rumah={rumah} data={data} otomatis={args.otomatis}")

    if args.hapus:
        if args.otomatis:
            hapus(rumah, data, args.ikut_data, args.folder_ikon)
            return
        akar = tk.Tk()
        akar.withdraw()
        if isyara_sedang_terbuka():
            messagebox.showinfo("Hapus Isyara", "Tutup dulu jendela Isyara, lalu ulangi.")
            return
        if not messagebox.askyesno("Hapus Isyara", "Hapus aplikasi Isyara dari laptop ini?"):
            return
        ikut = messagebox.askyesno("Hapus Isyara", "Hapus juga DATA Isyara (rekaman, model, dan kata buatanmu)?\n\n"
                                   "Pilih No supaya data tetap ada kalau nanti Isyara dipasang lagi.",
                                   default="no")
        hapus(rumah, data, ikut, args.folder_ikon)
        messagebox.showinfo("Hapus Isyara", "Isyara sudah dihapus dari laptop ini.")
        return

    if args.otomatis:
        versi = pasang(rumah, data, args.folder_ikon, lambda p: None, catat)
        catat(f"selesai pasang {versi}")
        return
    Jendela(args, rumah, data).akar.mainloop()


if __name__ == "__main__":
    main()
