"""Membuat paket website Isyara yang siap di-deploy ke hosting statis HTTPS (v2.0).

    & "$HOME\\.venvs\\isyara\\Scripts\\python.exe" scripts\\bikin_web.py

Website tidak butuh server program: cukup file statis (HTML, CSS, JS, JSON, WAV, PNG).
Skrip ini menyalin isi web/ yang dibutuhkan pengunjung (tanpa tests/ dan uji.html, yang hanya untuk
pengembang), lalu mengecek bahwa semua file yang dirujuk halaman benar-benar ada.

Hasil (di luar folder ClaudeOS, T02): HANYA 1 file. Isi website disusun di folder sementara lalu dihapus
(aturan Rama 09-12-2026: IsyaraRilis hanya berisi file yang siap dikirim).
    %USERPROFILE%\\IsyaraRilis\\Isyara-web-<versi>.zip     isi website (akar ZIP = akar situs)

Deploy / demo offline: ekstrak ZIP, lalu unggah ISI folder hasil ekstrak (index.html ada di akar) ke hosting
statis HTTPS mana saja, atau jalankan http.server dari folder itu.
Wajib HTTPS, karena browser hanya mengizinkan kamera di HTTPS atau localhost (T36).
Sebelum membuat paket: jalankan scripts\\ekspor_web.py setiap kali model berubah, lalu
node --test "web/tests/*.test.mjs" harus lulus.
"""
import hashlib
import json
import os
import re
import shutil
import stat
import sys
import tempfile
import time
import zipfile
from pathlib import Path

import _path  # noqa: F401
from isyara import __version__ as VERSI

REPO = Path(__file__).resolve().parents[1]
WEB = REPO / "web"
IKUT = ("index.html", "css", "js", "model", "audio", "contekan", "vendor")  # yang dibutuhkan pengunjung
RILIS = Path.home() / "IsyaraRilis"


def rujukan_lokal(folder: Path) -> list:
    """Semua file lokal yang dirujuk index.html dan file JS (href/src/import/fetch dengan teks tetap)."""
    hasil = []
    html = (folder / "index.html").read_text(encoding="utf-8")
    hasil += re.findall(r'(?:href|src)="(?!https?:|#|data:)([^"?]+)', html)
    for js in (folder / "js").glob("*.js"):
        isi = js.read_text(encoding="utf-8")
        hasil += [f"js/{m[2:]}" for m in re.findall(r'from "(\./[^"?]+)', isi)]
    return sorted(set(hasil))


def tempel_versi(folder: Path) -> str:
    """Tempel kode versi (?v=<sidik isi paket>) ke alamat app.js, CSS, dan semua import antar-JS (T44).

    Server statis (termasuk python http.server) sering tidak memberi aturan cache, jadi browser bisa memakai
    file lama dari cache dan mencampurnya dengan file baru. Satu file lama saja (mis. fitur.js tanpa
    sisiPython) membuat halaman macet di "Menyiapkan model...". Dengan kode versi, setiap paket baru punya
    alamat file baru. app.js meneruskan kode yang sama ke file data (model, contekan, suara): VERSI_URL.
    """
    h = hashlib.sha256()
    for f in sorted(p for p in folder.rglob("*") if p.is_file()):
        h.update(f.relative_to(folder).as_posix().encode())
        h.update(f.read_bytes())
    kode = h.hexdigest()[:10]
    html = folder / "index.html"
    t = html.read_text(encoding="utf-8")
    for lama in ('src="js/app.js"', 'href="css/isyara.css"'):
        if t.count(lama) != 1:
            raise SystemExit(f"[GAGAL] index.html: {lama} tidak ditemukan tepat 1 kali")
        t = t.replace(lama, lama[:-1] + f'?v={kode}"')
    html.write_text(t, encoding="utf-8")
    for js in (folder / "js").glob("*.js"):
        isi = js.read_text(encoding="utf-8")
        isi = re.sub(r'from "(\./[^"?]+\.js)"', rf'from "\1?v={kode}"', isi)
        js.write_text(isi, encoding="utf-8")
    return kode


def cek(folder: Path) -> list:
    """Kembalikan daftar masalah (kosong = siap deploy)."""
    masalah = [f"tidak ada: {r}" for r in rujukan_lokal(folder) if not (folder / r).is_file()]
    aturan = json.loads((folder / "model" / "aturan.json").read_text(encoding="utf-8"))
    for sistem in aturan["sistem"]:
        if not (folder / "model" / f"{sistem}.json").is_file():
            masalah.append(f"model {sistem}.json tidak ada (jalankan ekspor_web.py)")
        daftar = folder / "contekan" / sistem / "daftar.json"
        if daftar.is_file():
            for nama in json.loads(daftar.read_text(encoding="utf-8")).get("gambar", []):
                if not (daftar.parent / nama).is_file():
                    masalah.append(f"contekan {sistem}/{nama} tidak ada")
    for nama in ("huruf.bin", "kata.bin"):
        if not (folder / "audio" / nama).is_file():
            masalah.append(f"audio/{nama} tidak ada (jalankan suara_web.py)")
    for terlarang in ("tests", "uji.html"):
        if (folder / terlarang).exists():
            masalah.append(f"{terlarang} ikut tersalin (hanya untuk pengembang)")
    return masalah


def hapus_folder(path: Path, coba: int = 5):
    """rmtree dengan percobaan ulang: Defender/indexer kadang memegang file sesaat (sama dengan bikin_paket.py).
    Folder hasil salinan bisa bertanda ReadOnly (ikut dari folder asal); tanda itu dibuang dulu supaya bisa dihapus."""
    def buka_kunci(fungsi, p, _):
        os.chmod(p, stat.S_IWRITE)
        fungsi(p)

    for i in range(coba):
        try:
            shutil.rmtree(path, onerror=buka_kunci)
            return
        except FileNotFoundError:
            return
        except PermissionError:
            if i == coba - 1:
                raise
            time.sleep(2)


def main():
    # Isi website disusun di folder sementara; yang tertinggal di IsyaraRilis hanya ZIP-nya (Rama 09-12-2026).
    sementara = Path(tempfile.mkdtemp(prefix="isyara-web-"))
    try:
        susun(sementara / f"Isyara-web-{VERSI}")
    finally:
        hapus_folder(sementara)  # membuang tanda ReadOnly dulu (T42)


def susun(tujuan: Path):
    tujuan.mkdir(parents=True)
    RILIS.mkdir(exist_ok=True)
    for nama in IKUT:
        asal = WEB / nama
        if asal.is_dir():
            shutil.copytree(asal, tujuan / nama)
        else:
            shutil.copy2(asal, tujuan / nama)
    kode = tempel_versi(tujuan)
    (tujuan / ".nojekyll").write_text("", encoding="utf-8")  # GitHub Pages: kirim file apa adanya, tanpa Jekyll
    (tujuan / "CNAME").write_text("isyara.site\n", encoding="utf-8")  # domain sendiri; tanpa ini deploy ulang memutus domain
    masalah = cek(tujuan)
    tanpa_kode = [f"js/{js.name}: import tanpa ?v=" for js in (tujuan / "js").glob("*.js")
                  if re.search(r'from "\./[^"?]+\.js"', js.read_text(encoding="utf-8"))]
    masalah += tanpa_kode
    if masalah:
        print("[GAGAL] Paket website belum siap:")
        for m in masalah:
            print("  -", m)
        sys.exit(1)
    arsip = RILIS / f"Isyara-web-{VERSI}.zip"
    with zipfile.ZipFile(arsip, "w", zipfile.ZIP_DEFLATED) as z:
        for f in sorted(tujuan.rglob("*")):
            if f.is_file():
                z.write(f, f.relative_to(tujuan).as_posix())
    jumlah = sum(1 for f in tujuan.rglob("*") if f.is_file())
    print(f"[LULUS] Website {VERSI} siap deploy: {jumlah} file, {arsip.stat().st_size / 1e6:.1f} MB, kode versi {kode}")
    print(f"  ZIP    : {arsip}")
    print("  Coba dulu di laptop: ekstrak ZIP ke sebuah folder, lalu")
    print('  & "$HOME\\.venvs\\isyara\\Scripts\\python.exe" -m http.server 8765 --bind 127.0.0.1 --directory "<folder ekstrak>"')
    print("  lalu buka http://localhost:8765/")


if __name__ == "__main__":
    main()
