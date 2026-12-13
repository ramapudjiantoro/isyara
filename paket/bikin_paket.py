"""Membuat paket Isyara untuk dikirim ke laptop tim (dijalankan Rama, dengan venv Isyara).

    & "$HOME\\.venvs\\isyara\\Scripts\\python.exe" paket\\bikin_paket.py

Hasil (di luar folder ClaudeOS, supaya ribuan file tidak ikut disinkron Google Drive, T02):
    %USERPROFILE%\\IsyaraRilis\\Isyara-<versi>.zip             installer lengkap (±200-250 MB)
    %USERPROFILE%\\IsyaraRilis\\Isyara-pembaruan-<versi>.zip   pembaruan program saja (beberapa MB)
    %USERPROFILE%\\IsyaraRilis\\manifest.json                  untuk pembaruan otomatis (opsional)
Isi installer disusun di folder sementara Windows lalu dihapus: di IsyaraRilis hanya tertinggal file
yang siap dikirim (aturan Rama 09-12-2026).

Susunan ZIP installer (sengaja SEDIKIT file: "Extract All" Windows hanya ±20 file/detik, T26):
    Isyara-<versi>/Pasang Isyara.cmd, BACA DULU.txt
    Isyara-<versi>/isyara/python/      Python inti: exe, DLL, python311.zip (pustaka standar), tcl (±700 file)
    Isyara-<versi>/isyara/muatan.zip   library (site-packages) + program app/<versi>: 1 file, diekstrak installer
    Isyara-<versi>/isyara/pasang.pyw, mulai.pyw, aktif.txt, runtime.json, rilis.json, isyara.ico

Kenapa bukan exe? Smart App Control di Windows 11 memblokir exe tanpa tanda tangan digital (T25).
Paket ini memakai Python resmi (pythonw.exe bertanda tangan Python Software Foundation).
Kenapa Python + library disalin dari venv, bukan pip install di laptop tim? MediaPipe 0.10.14 sudah
tidak tersedia di PyPI untuk Windows (T24); venv Rama adalah salinan yang terbukti jalan.
"""
import argparse
import compileall
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
PAKET = Path(__file__).resolve().parent
sys.path.insert(0, str(REPO / "src"))
from isyara import __version__ as VERSI  # noqa: E402
from isyara import config, suara  # noqa: E402

RUNTIME = 1  # naikkan kalau isi python/ (versi Python atau library) berubah: pembaruan ZIP tidak cukup
# Dari Python dasar: yang tidak dibutuhkan aplikasi.
BUANG_PYTHON = {"Scripts", "Doc", "Tools", "include", "libs", "test", "tests", "idlelib", "turtledemo",
                "ensurepip", "__pycache__", "site-packages", "venv", "lib2to3", "pydoc_data"}
# Dari site-packages venv: alat pengembang dan library yang tidak pernah dimuat aplikasi
# (jax/jaxlib ikut terpasang bersama mediapipe tapi tidak dipakai mp.solutions: dicek 06-12-2026).
BUANG_LIBRARY = ("jax", "jaxlib", "pytest", "_pytest", "pip", "setuptools", "pyinstaller", "_pyinstaller",
                 "pluggy", "iniconfig", "pygments", "colorama", "__pycache__",
                 "_distutils_hack", "distutils-precedence.pth")


def hapus_folder(path: Path, coba: int = 5):
    """rmtree dengan percobaan ulang: Defender/indexer kadang memegang file hasil build sesaat."""
    import time
    for i in range(coba):
        try:
            shutil.rmtree(path)
            return
        except FileNotFoundError:
            return
        except PermissionError:
            if i == coba - 1:
                raise
            time.sleep(2)


def saring(nama: str, buang) -> bool:
    n = nama.lower()
    return any(n == b or n.startswith(b + "-") or n.startswith(b + ".") for b in buang)


def salin(asal: Path, tujuan: Path, buang=()):
    shutil.copytree(asal, tujuan, ignore=lambda d, isi: [i for i in isi if saring(i, buang)], dirs_exist_ok=True)


def cek_venv():
    import mediapipe
    v = sys.version_info
    if (v.major, v.minor) != (3, 11) or sys.prefix == sys.base_prefix:
        raise SystemExit("Jalankan dengan venv Isyara: & \"$HOME\\.venvs\\isyara\\Scripts\\python.exe\" paket\\bikin_paket.py")
    if mediapipe.__version__ != "0.10.14":
        raise SystemExit(f"mediapipe {mediapipe.__version__}, harus 0.10.14 (T24)")


def susun_app(tujuan: Path):
    """app/<versi>/: kode, dokumen, aset, dan data bawaan (rekaman + model + suara huruf)."""
    for nama in ("src", "scripts", "aset", "docs"):
        salin(REPO / nama, tujuan / nama, ("__pycache__",))
    for nama in ("GUIDELINE.md", "README.md"):
        shutil.copy2(REPO / nama, tujuan / nama)
    shutil.copy2(PAKET / "PANDUAN.html", tujuan / "PANDUAN.html")
    bawaan = tujuan / "bawaan"
    for sistem in ("sibi", "bisindo"):
        if (REPO / "data" / "raw" / sistem).is_dir():
            salin(REPO / "data" / "raw" / sistem, bawaan / "data" / "raw" / sistem)
        model = REPO / "models" / f"{sistem}.joblib"
        if model.is_file():
            (bawaan / "models").mkdir(parents=True, exist_ok=True)
            shutil.copy2(model, bawaan / "models" / model.name)
    (bawaan / "audio").mkdir(parents=True, exist_ok=True)
    teks_suara = (list(map(chr, range(65, 91))) + ["Halo, ini Isyara. Suara bahasa Indonesia siap."]
                  + list(config.KATA_SUARA_BAWAAN))  # kata demo: tetap bersuara tanpa suara Indonesia
    for teks in teks_suara:  # hanya suara huruf (bukan sisa uji coba di audio/)
        f = REPO / "audio" / suara.nama_berkas(teks)
        if f.is_file():
            shutil.copy2(f, bawaan / "audio" / f.name)


def zip_folder(folder: Path, tujuan: Path, awalan: str):
    with zipfile.ZipFile(tujuan, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        for f in sorted(folder.rglob("*")):
            if f.is_file():
                z.write(f, f"{awalan}/{f.relative_to(folder).as_posix()}" if awalan else f.relative_to(folder).as_posix())


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for blok in iter(lambda: f.read(1 << 20), b""):
            h.update(blok)
    return h.hexdigest()


BUANG_TCL = {"tzdata", "tix8.4.3", "nmake", "demos", "images"}  # tidak dipakai jendela Tk Isyara


def susun_python_inti(tujuan: Path):
    """Python dasar tanpa folder Lib: pustaka standar dimampatkan ke python311.zip (seperti distribusi
    'embeddable' resmi python.org). Python otomatis mencari python311.zip di sebelah python311.dll."""
    dasar = Path(sys.base_prefix)
    tujuan.mkdir(parents=True)
    for f in dasar.iterdir():
        if f.is_file() and f.suffix.lower() in (".exe", ".dll", ".txt"):
            shutil.copy2(f, tujuan / f.name)
    salin(dasar / "DLLs", tujuan / "DLLs")
    shutil.copytree(dasar / "tcl", tujuan / "tcl", ignore=lambda d, isi: [
        i for i in isi if i in BUANG_TCL or i.endswith((".lib", ".sh"))])
    zip_std = zipfile.PyZipFile(tujuan / f"python{sys.version_info.major}{sys.version_info.minor}.zip", "w",
                                zipfile.ZIP_DEFLATED, optimize=0)
    with zip_std:
        lib = dasar / "Lib"
        for f in sorted(lib.iterdir()):
            if saring(f.name, BUANG_PYTHON):
                continue
            if f.is_dir() and (f / "__init__.py").is_file():
                zip_std.writepy(str(f), filterfunc=lambda p: not saring(Path(p).name, BUANG_PYTHON))
            elif f.suffix == ".py":
                zip_std.writepy(str(f))
    (tujuan / "Lib" / "site-packages").mkdir(parents=True)


def susun_muatan(tujuan_zip: Path, app_sementara: Path):
    """muatan.zip: python/Lib/site-packages/** (dari venv, sudah dikompilasi) + app/<versi>/**."""
    with tempfile.TemporaryDirectory() as tmp:
        sp = Path(tmp) / "site-packages"
        salin(Path(sys.prefix) / "Lib" / "site-packages", sp, BUANG_LIBRARY)
        compileall.compile_dir(sp, quiet=1, workers=0,
                               invalidation_mode=compileall.py_compile.PycInvalidationMode.UNCHECKED_HASH)
        with zipfile.ZipFile(tujuan_zip, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as z:
            for f in sorted(sp.rglob("*")):
                if f.is_file():
                    z.write(f, "python/Lib/site-packages/" + f.relative_to(sp).as_posix())
            for f in sorted(app_sementara.rglob("*")):
                if f.is_file():
                    z.write(f, f"app/{VERSI}/" + f.relative_to(app_sementara).as_posix())


def uji_pasang(isyara: Path):
    """Pasang paket ke folder sementara lewat installer asli (pasang.pyw --otomatis), lalu jalankan
    Python HASIL PASANG: MediaPipe, model, dan GUI harus bisa dimuat."""
    with tempfile.TemporaryDirectory() as tmp:
        rumah, data, ikon = Path(tmp) / "Programs" / "Isyara", Path(tmp) / "data", Path(tmp) / "ikon"
        env = dict(os.environ, PYTHONPATH="", PYTHONHOME="", LOCALAPPDATA=tmp)
        subprocess.run([str(isyara / "python" / "python.exe"), str(isyara / "pasang.pyw"), "--otomatis",
                        "--tujuan", str(rumah), "--data", str(data), "--folder-ikon", str(ikon)],
                       env=env, check=True, timeout=900)
        if not (ikon / "Isyara.lnk").is_file():
            raise SystemExit("Uji pasang GAGAL: ikon tidak dibuat.")
        kode = ("import sys, numpy as np, mediapipe as mp, tkinter;"
                "sys.path.insert(0, r'%s');"
                "from isyara import model, launcher, lingkungan;"
                "print('salin bawaan:', lingkungan.siapkan_data());"
                "h = mp.solutions.hands.Hands(max_num_hands=2); h.process(np.zeros((480,640,3), np.uint8));"
                "[print(s, len(model.muat(s)['model'].classes_), 'isyarat') for s in ('sibi','bisindo')];"
                "print('UJI PASANG LULUS')") % (rumah / "app" / VERSI / "src")
        env.update(ISYARA_DATA=str(data), ISYARA_RUMAH=str(rumah))
        hasil = subprocess.run([str(rumah / "python" / "python.exe"), "-c", kode], env=env, capture_output=True,
                               text=True, timeout=300)
        jumlah = sum(1 for f in rumah.rglob("*") if f.is_file())
    print(hasil.stdout.strip() + f"\n(terpasang: {jumlah} file)")
    if "UJI PASANG LULUS" not in hasil.stdout:
        print(hasil.stderr[-3000:])
        raise SystemExit("Uji pasang GAGAL: paket tidak dibuat.")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--keluar", default=str(Path.home() / "IsyaraRilis"))
    p.add_argument("--url-manifest", default="", help="alamat manifest.json untuk pembaruan otomatis (boleh kosong)")
    p.add_argument("--url-pembaruan", default="", help="alamat unduh Isyara-pembaruan-<versi>.zip (untuk manifest)")
    args = p.parse_args()
    cek_venv()
    keluar = Path(args.keluar)
    keluar.mkdir(parents=True, exist_ok=True)
    sementara = Path(tempfile.mkdtemp(prefix="isyara-paket-"))
    try:
        susun_paket(args, keluar, sementara / f"Isyara-{VERSI}")
    finally:
        hapus_folder(sementara)


def susun_paket(args, keluar: Path, akar: Path):
    isyara = akar / "isyara"
    print(f"Menyusun Isyara {VERSI} di {akar} ...")

    print("1/5 Python inti (pustaka standar -> python311.zip)")
    susun_python_inti(isyara / "python")
    print("2/5 Program + data bawaan + library -> muatan.zip")
    with tempfile.TemporaryDirectory() as tmp:
        susun_app(Path(tmp) / "app")
        susun_muatan(isyara / "muatan.zip", Path(tmp) / "app")
    for nama in ("mulai.pyw", "pasang.pyw"):
        shutil.copy2(PAKET / nama, isyara / nama)
    shutil.copy2(REPO / "aset" / "isyara.ico", isyara / "isyara.ico")
    (isyara / "aktif.txt").write_text(VERSI, encoding="utf-8")
    (isyara / "runtime.json").write_text(json.dumps({"runtime": RUNTIME, "python": sys.version.split()[0],
                                                    "mediapipe": "0.10.14"}), encoding="utf-8")
    (isyara / "rilis.json").write_text(json.dumps({"url_manifest": args.url_manifest}), encoding="utf-8")
    shutil.copy2(PAKET / "Pasang Isyara.cmd", akar / "Pasang Isyara.cmd")
    shutil.copy2(PAKET / "BACA DULU.txt", akar / "BACA DULU.txt")

    print("3/5 Uji pasang (installer asli -> folder sementara -> jalankan)")
    uji_pasang(isyara)

    print("4/5 ZIP installer")
    lengkap = keluar / f"Isyara-{VERSI}.zip"
    zip_folder(akar, lengkap, f"Isyara-{VERSI}")
    print("5/5 ZIP pembaruan + manifest")
    pembaruan = keluar / f"Isyara-pembaruan-{VERSI}.zip"
    with tempfile.TemporaryDirectory() as tmp:
        susun_app(Path(tmp) / "app")
        (Path(tmp) / "versi.json").write_text(json.dumps({"versi": VERSI, "butuh_runtime": RUNTIME}), encoding="utf-8")
        zip_folder(Path(tmp), pembaruan, "")
    manifest = {"versi": VERSI, "url": args.url_pembaruan, "sha256": sha256(pembaruan), "butuh_runtime": RUNTIME}
    (keluar / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    mb = lambda f: f"{f.stat().st_size / 1e6:.0f} MB"  # noqa: E731
    jumlah = sum(1 for f in akar.rglob("*") if f.is_file())
    print(f"\nSELESAI.\n  Installer : {lengkap} ({mb(lengkap)}, {jumlah} file untuk diekstrak)\n"
          f"  Pembaruan : {pembaruan} ({mb(pembaruan)})\n  Manifest  : {keluar / 'manifest.json'}")


if __name__ == "__main__":
    main()
