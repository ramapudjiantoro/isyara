"""Pembaruan program Isyara yang terpasang, tanpa memasang ulang dan tanpa menyentuh data pengguna.

Susunan instalasi (folder RUMAH, mis. %LOCALAPPDATA%\\Programs\\Isyara):
    python/            Python + library (runtime), jarang berubah
    app/1.0.0/         program versi 1.0.0 (src, scripts, bawaan, dokumen)
    app/1.0.1/         program versi baru, dipasang di sebelahnya
    aktif.txt          versi yang dijalankan, mis. "1.0.1"
    sebelumnya.txt     versi sebelumnya (untuk kembali kalau versi baru bermasalah)
    runtime.json       versi runtime, mis. {"runtime": 1}
    rilis.json         {"url_manifest": "..."} alamat pengecekan pembaruan (boleh kosong)

Paket pembaruan = ZIP berisi versi.json ({"versi": "1.0.1", "butuh_runtime": 1}) + folder app/.
ZIP bisa diunduh otomatis (tombol Perbarui) atau dipilih dari file (mis. kiriman WhatsApp).
File yang diekstrak Python tidak membawa tanda "unduhan internet", jadi tidak diblokir
Smart App Control (T25).
"""
import hashlib
import json
import shutil
import tempfile
import urllib.request
import zipfile
from pathlib import Path

from isyara import __version__


class GagalPerbarui(Exception):
    """Pesannya bisa langsung ditampilkan ke pengguna."""


def versi_tuple(v: str) -> tuple:
    return tuple(int(x) for x in str(v).strip().split("."))


def baca_json(path: Path, awal=None):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return awal if awal is not None else {}


def url_manifest(rumah: Path) -> str:
    return baca_json(rumah / "rilis.json").get("url_manifest", "").strip()


def cek(url: str, timeout: int = 15) -> dict:
    """Ambil manifest {versi, url, sha256, catatan, butuh_runtime}. GagalPerbarui kalau tidak bisa."""
    try:
        with urllib.request.urlopen(url, timeout=timeout) as r:
            manifest = json.loads(r.read().decode("utf-8"))
    except Exception as e:
        raise GagalPerbarui(f"Tidak bisa mengecek pembaruan. Pastikan laptop terhubung internet. ({e})") from e
    if "versi" not in manifest or "url" not in manifest:
        raise GagalPerbarui("Data pembaruan dari server tidak lengkap.")
    return manifest


def ada_versi_baru(manifest: dict, versi_sekarang: str = __version__) -> bool:
    return versi_tuple(manifest["versi"]) > versi_tuple(versi_sekarang)


def unduh(url: str, tujuan: Path, kemajuan=None) -> Path:
    """Unduh file ke tujuan. kemajuan(persen) dipanggil berkala kalau ukuran diketahui."""
    try:
        with urllib.request.urlopen(url, timeout=30) as r, open(tujuan, "wb") as f:
            total = int(r.headers.get("Content-Length") or 0)
            didapat = 0
            while True:
                blok = r.read(1 << 16)
                if not blok:
                    break
                f.write(blok)
                didapat += len(blok)
                if kemajuan and total:
                    kemajuan(100 * didapat / total)
    except Exception as e:
        raise GagalPerbarui(f"Gagal mengunduh pembaruan: {e}") from e
    return tujuan


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for blok in iter(lambda: f.read(1 << 20), b""):
            h.update(blok)
    return h.hexdigest()


def pasang_zip(zip_path: Path, rumah: Path, sha_harus: str | None = None) -> str:
    """Pasang paket pembaruan ke rumah/app/<versi>, lalu jadikan aktif. Kembalikan versinya."""
    zip_path, rumah = Path(zip_path), Path(rumah)
    if sha_harus and sha256(zip_path).lower() != sha_harus.lower():
        raise GagalPerbarui("File pembaruan rusak atau tidak lengkap (cek sha256 gagal). Coba unduh lagi.")
    try:
        arsip = zipfile.ZipFile(zip_path)
    except zipfile.BadZipFile:
        raise GagalPerbarui("File yang dipilih bukan paket pembaruan Isyara (bukan ZIP).") from None
    with arsip:
        try:
            info = json.loads(arsip.read("versi.json"))
        except KeyError:
            raise GagalPerbarui("File yang dipilih bukan paket pembaruan Isyara (versi.json tidak ada).") from None
        versi = str(info["versi"])
        runtime = baca_json(rumah / "runtime.json").get("runtime", 1)
        if int(info.get("butuh_runtime", 1)) > int(runtime):
            raise GagalPerbarui(f"Versi {versi} butuh installer lengkap yang baru. "
                                "Minta file installer Isyara terbaru ke pembuat aplikasi.")
        app = rumah / "app"
        tujuan, sementara = app / versi, app / f"{versi}.baru"
        if sementara.exists():
            shutil.rmtree(sementara)
        sementara.mkdir(parents=True)
        for nama in arsip.namelist():
            if not nama.startswith("app/") or nama.endswith("/"):
                continue
            target = (sementara / nama[len("app/"):]).resolve()
            if sementara.resolve() not in target.parents:  # cegah path aneh (../) keluar folder
                raise GagalPerbarui("Isi paket pembaruan tidak wajar, dibatalkan.")
            target.parent.mkdir(parents=True, exist_ok=True)
            with arsip.open(nama) as sumber, open(target, "wb") as f:
                shutil.copyfileobj(sumber, f)
    if not (sementara / "src" / "isyara" / "__init__.py").is_file():
        shutil.rmtree(sementara)
        raise GagalPerbarui("Paket pembaruan tidak lengkap (kode program tidak ditemukan).")
    if tujuan.exists():
        shutil.rmtree(tujuan)
    sementara.rename(tujuan)
    aktifkan(rumah, versi)
    return versi


def versi_aktif(rumah: Path) -> str:
    try:
        return (Path(rumah) / "aktif.txt").read_text(encoding="utf-8").strip()
    except OSError:
        return ""


def aktifkan(rumah: Path, versi: str) -> None:
    """Jadikan versi ini yang dijalankan. Simpan maksimal 2 versi (aktif + sebelumnya)."""
    rumah = Path(rumah)
    lama = versi_aktif(rumah)
    if lama and lama != versi:
        (rumah / "sebelumnya.txt").write_text(lama, encoding="utf-8")
    sementara = rumah / "aktif.tmp"
    sementara.write_text(versi, encoding="utf-8")
    sementara.replace(rumah / "aktif.txt")
    try:
        sebelumnya = (rumah / "sebelumnya.txt").read_text(encoding="utf-8").strip()
    except OSError:
        sebelumnya = ""
    simpan = {versi, sebelumnya}
    for p in (rumah / "app").iterdir():
        if p.is_dir() and p.name not in simpan:
            shutil.rmtree(p, ignore_errors=True)


def kembali_ke_sebelumnya(rumah: Path) -> str:
    """Pakai lagi versi sebelumnya (kalau versi baru bermasalah)."""
    rumah = Path(rumah)
    try:
        lama = (rumah / "sebelumnya.txt").read_text(encoding="utf-8").strip()
    except OSError:
        raise GagalPerbarui("Tidak ada versi sebelumnya yang tersimpan.") from None
    if not (rumah / "app" / lama).is_dir():
        raise GagalPerbarui(f"Versi {lama} sudah tidak ada di laptop ini.")
    aktifkan(rumah, lama)
    return lama


def perbarui_dari_internet(rumah: Path, kemajuan=None) -> str | None:
    """Cek + unduh + pasang. None kalau sudah versi terbaru."""
    url = url_manifest(rumah)
    if not url:
        raise GagalPerbarui("Alamat pembaruan otomatis belum diatur. Minta file pembaruan (ZIP) ke "
                            "pembuat aplikasi, lalu pilih 'Perbarui dari file'.")
    manifest = cek(url)
    if not ada_versi_baru(manifest):
        return None
    with tempfile.TemporaryDirectory() as tmp:
        zip_path = unduh(manifest["url"], Path(tmp) / "pembaruan.zip", kemajuan)
        return pasang_zip(zip_path, rumah, manifest.get("sha256"))
