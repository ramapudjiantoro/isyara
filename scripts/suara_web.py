"""Membuat paket suara website: satu suara neural (Microsoft "Gadis", id-ID) untuk SEMUA perangkat.

Dijalankan dengan venv KHUSUS BUILD (bukan venv aplikasi), karena butuh alat edge-tts:
    & "$HOME\\.venvs\\isyara-suara\\Scripts\\python.exe" scripts\\suara_web.py
    (sekali saja: python -m venv "$HOME\\.venvs\\isyara-suara"; lalu ...\\pip install edge-tts)

Kenapa: suara bawaan browser/HP berbeda-beda (T52), dan rekaman Andika yang dulu dikompres 4-bit terdengar
berdesis dan kaku (T56). Website karena itu hanya memutar rekamannya sendiri dari web/audio/:
    huruf.bin   huruf A-Z + kata demo (kecil, dimuat di awal)
    kata.bin    kata umum (aset/kata_umum.txt) + suku kata (dimuat di latar belakang)
Kata yang tidak ada di daftar dirangkai dari suku kata oleh web/js/suara.js, jadi suaranya tetap sama.

Internet hanya dibutuhkan saat skrip ini dijalankan. Website tetap tidak memuat apa pun dari luar (T41).
Catatan izin: edge-tts memakai layanan "Read Aloud" Microsoft Edge. Untuk lomba non-komersial wajar; untuk
produk komersial pakai Azure Speech resmi (suara yang sama).

Format .bin versi 2: [4 byte panjang kepala][kepala JSON][data]. Kepala =
{"versi": 2, "format": "mp3", "klip": {kunci: [mulai, panjang]}}. Data = potongan MP3 (24 kHz mono) yang
disambung; tiap klip MP3 utuh. Hening di ujung dan volume dirapikan di browser setelah di-decode (suara.js).
Rekaman disimpan di folder cache (%TEMP%\\isyara-suara-neural), jadi kalau terputus cukup jalankan lagi.
"""
import asyncio
import audioop  # bawaan Python 3.11 (venv build dikunci 3.11): menghitung keras-pelan suara per frame
import base64
import hashlib
import json
import os
import struct
import subprocess
import sys
import tempfile
import wave
from pathlib import Path

import edge_tts

REPO = Path(__file__).resolve().parents[1]
TUJUAN = REPO / "web" / "audio"
CACHE = Path(os.environ.get("TEMP", REPO)) / "isyara-suara-neural"
SUARA = "id-ID-GadisNeural"
PARALEL = 6
KATA_DEMO = ("halo",)  # sama dengan config.KATA_SUARA_BAWAAN (dimuat bersama huruf, supaya demo HALO langsung bunyi)

# Harus sama dengan AWAL / VOKAL / AKHIR di web/js/suara.js (dijaga web/tests/suara.test.mjs).
AWAL = ["", "b", "c", "d", "f", "g", "h", "j", "k", "l", "m", "n", "p", "r", "s", "t", "w", "y", "z", "ng", "ny", "sy"]
VOKAL = ["a", "i", "u", "e", "o"]
AKHIR = ["", "h", "k", "l", "m", "n", "p", "r", "s", "t", "ng"]
# Huruf dibacakan lewat NAMA hurufnya dalam bahasa Indonesia, supaya tidak dibaca seperti huruf Inggris.
EJAAN_HURUF = {"A": "a", "B": "be", "C": "ce", "D": "de", "E": "e", "F": "ef", "G": "ge", "H": "ha", "I": "i",
               "J": "je", "K": "ka", "L": "el", "M": "em", "N": "en", "O": "o", "P": "pe", "Q": "ki", "R": "er",
               "S": "es", "T": "te", "U": "u", "V": "ve", "W": "we", "X": "eks", "Y": "ye", "Z": "zet"}
# Teks yang dibaca lain dari tulisannya (singkatan): ditulis ulang saat dibuat.
EJAAN = {"ugm": "u ge em", "tv": "tivi", "hp": "ha pe", "wc": "we ce", "ok": "oke", "bisindo": "bisindo",
         "sibi": "sibi"}


def daftar_kata() -> list:
    kata = []
    for baris in (REPO / "aset" / "kata_umum.txt").read_text(encoding="utf-8").splitlines():
        if not baris.startswith("#"):
            kata += baris.split()
    return list(dict.fromkeys(kata))


def berkas_cache(teks: str) -> Path:
    return CACHE / f"{hashlib.sha1(f'{SUARA}|{teks}'.encode()).hexdigest()[:16]}.mp3"


async def buat_satu(teks: str, batas: asyncio.Semaphore) -> bytes:
    """Satu teks -> MP3. Dari cache kalau sudah pernah dibuat; dicoba ulang 3x kalau koneksi putus."""
    path = berkas_cache(teks)
    if path.is_file() and path.stat().st_size > 500:
        return path.read_bytes()
    async with batas:
        for coba in range(3):
            try:
                data = b""
                async for bagian in edge_tts.Communicate(teks, SUARA).stream():
                    if bagian["type"] == "audio":
                        data += bagian["data"]
                if len(data) < 500 or data[:2] not in (b"\xff\xf3", b"\xff\xf2", b"\xff\xfb", b"ID"):
                    raise RuntimeError(f"hasil bukan MP3 ({len(data)} byte)")
                path.write_bytes(data)
                return data
            except Exception as e:  # noqa: BLE001  (jaringan / layanan): coba lagi, lalu menyerah dengan pesan jelas
                if coba == 2:
                    raise SystemExit(f"[GAGAL] membuat suara '{teks}': {e}. Butuh internet; jalankan ulang nanti.")
                await asyncio.sleep(2 * (coba + 1))


async def buat_semua(teks: dict) -> dict:
    """{kunci: teks yang diucapkan} -> {kunci: MP3}."""
    CACHE.mkdir(parents=True, exist_ok=True)
    batas = asyncio.Semaphore(PARALEL)
    kunci = list(teks)
    hasil = []
    for i in range(0, len(kunci), 200):  # per 200 supaya kemajuan terlihat
        hasil += await asyncio.gather(*(buat_satu(teks[k], batas) for k in kunci[i:i + 200]))
        print(f"  {min(i + 200, len(kunci))}/{len(kunci)}", flush=True)
    return dict(zip(kunci, hasil))


# ---------- buang hening di BELAKANG klip (T56) ----------
# Layanan suara menambah hening +-1 detik di akhir setiap klip; tanpa dibuang, kata.bin jadi 31 MB.
# MP3 tidak di-encode ulang: frame MP3 di belakang dibuang utuh. Ini aman karena data sebuah frame MP3 hanya
# bisa "meminjam" ruang frame SEBELUMNYA (bit reservoir), tidak pernah frame sesudahnya. Hening di DEPAN
# (+-0,2 dtk) sengaja dibiarkan: membuangnya bisa merusak frame pertama di sebagian browser; browser
# merapikannya sendiri (rapikan() di suara.js).
SISA_FRAME = 4  # frame (24 ms) yang tetap disisakan setelah bunyi terakhir, untuk ekor huruf dan jeda decoder
BITRATE = {1: 8, 2: 16, 3: 24, 4: 32, 5: 40, 6: 48, 7: 56, 8: 64, 9: 80, 10: 96, 11: 112, 12: 128, 13: 144, 14: 160}

# Decoder MP3 bawaan Windows (WinRT MediaTranscoder): file Microsoft bertanda tangan, jadi tidak diblokir
# Smart App Control (library decoder pihak ketiga diblokir, T25). Satu proses untuk semua klip.
_PS_DEKODE = r"""
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Runtime.WindowsRuntime
$m = [System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object { $_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1 }
$op = ($m | Where-Object { $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1' })[0]
$aksi = ($m | Where-Object { $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncActionWithProgress`1' })[0]
function Await($o, $t) { $x = $op.MakeGenericMethod($t).Invoke($null, @($o)); $x.Wait(-1) | Out-Null; $x.Result }
[Windows.Storage.StorageFile,Windows.Storage,ContentType=WindowsRuntime] | Out-Null
[Windows.Storage.StorageFolder,Windows.Storage,ContentType=WindowsRuntime] | Out-Null
[Windows.Media.Transcoding.MediaTranscoder,Windows.Media.Transcoding,ContentType=WindowsRuntime] | Out-Null
[Windows.Media.MediaProperties.MediaEncodingProfile,Windows.Media.MediaProperties,ContentType=WindowsRuntime] | Out-Null
$tc = New-Object Windows.Media.Transcoding.MediaTranscoder
$profil = [Windows.Media.MediaProperties.MediaEncodingProfile]::CreateWav([Windows.Media.MediaProperties.AudioEncodingQuality]::High)
$folder = Await ([Windows.Storage.StorageFolder]::GetFolderFromPathAsync($env:ISYARA_KELUAR)) ([Windows.Storage.StorageFolder])
foreach ($p in [System.IO.File]::ReadAllLines($env:ISYARA_DAFTAR)) {
  $src = Await ([Windows.Storage.StorageFile]::GetFileFromPathAsync($p)) ([Windows.Storage.StorageFile])
  $nama = [System.IO.Path]::GetFileNameWithoutExtension($p) + '.wav'
  $dst = Await ($folder.CreateFileAsync($nama, [Windows.Storage.CreationCollisionOption]::ReplaceExisting)) ([Windows.Storage.StorageFile])
  $siap = Await ($tc.PrepareFileTranscodeAsync($src, $dst, $profil)) ([Windows.Media.Transcoding.PrepareTranscodeResult])
  if (-not $siap.CanTranscode) { throw "tidak bisa di-decode: $p ($($siap.FailureReason))" }
  $x = $aksi.MakeGenericMethod([double]).Invoke($null, @($siap.TranscodeAsync())); $x.Wait(-1) | Out-Null
}
"""


def frame_mp3(mp3: bytes) -> list:
    """Batas setiap frame MP3 (MPEG-2 layer 3, hasil layanan suara): [(mulai, panjang), ...]."""
    hasil, i = [], 0
    while i + 4 <= len(mp3):
        if mp3[i] != 0xFF or (mp3[i + 1] & 0xE0) != 0xE0:
            raise SystemExit(f"[GAGAL] MP3 rusak di byte {i}")
        hz = {0: 22050, 1: 24000, 2: 16000}[(mp3[i + 2] >> 2) & 3]
        panjang = 72 * BITRATE[mp3[i + 2] >> 4] * 1000 // hz + ((mp3[i + 2] >> 1) & 1)
        hasil.append((i, panjang))
        i += panjang
    return hasil


def frame_terakhir_berbunyi(wav: Path) -> int:
    """Nomor frame MP3 (per 576 sampel 24 kHz = 24 ms) yang terakhir masih berisi suara."""
    with wave.open(str(wav)) as w:
        lebar, n_kanal, hz = w.getsampwidth(), w.getnchannels(), w.getframerate()
        data = w.readframes(w.getnframes())
    jendela = 576 * hz // 24000 * lebar * n_kanal
    keras = [audioop.rms(data[i:i + jendela], lebar) for i in range(0, len(data), jendela)]
    ambang = max(30, max(keras) * 0.005)
    return max((i for i, k in enumerate(keras) if k > ambang), default=len(keras) - 1)


def potong_belakang(klip: dict) -> dict:
    """{kunci: MP3} -> {kunci: MP3 tanpa hening di belakang}. Hasil analisis disimpan di cache (*.akhir)."""
    akhir = {}
    perlu = []
    for kunci, mp3 in klip.items():
        catatan = CACHE / f"{hashlib.sha1(mp3).hexdigest()[:16]}.akhir"
        if catatan.is_file():
            akhir[kunci] = int(catatan.read_text())
        else:
            perlu.append(kunci)
    if perlu:
        print(f"Mencari ujung suara {len(perlu)} klip (decoder Windows, +-0,1 dtk per klip)...", flush=True)
        with tempfile.TemporaryDirectory(prefix="isyara-dekode-") as f:
            folder = Path(f)
            asal = {}
            for n, kunci in enumerate(perlu):
                asal[kunci] = folder / f"{n:05d}.mp3"
                asal[kunci].write_bytes(klip[kunci])
            (folder / "daftar.txt").write_text("\n".join(str(asal[k]) for k in perlu), encoding="utf-8")
            kode = base64.b64encode(_PS_DEKODE.encode("utf-16-le")).decode("ascii")
            env = dict(os.environ, ISYARA_DAFTAR=str(folder / "daftar.txt"), ISYARA_KELUAR=str(folder))
            h = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-EncodedCommand", kode],
                               env=env, capture_output=True, text=True)
            if h.returncode != 0:
                raise SystemExit(f"[GAGAL] decode MP3: {(h.stderr or h.stdout)[-800:]}")
            for kunci in perlu:
                akhir[kunci] = frame_terakhir_berbunyi(asal[kunci].with_suffix(".wav"))
                (CACHE / f"{hashlib.sha1(klip[kunci]).hexdigest()[:16]}.akhir").write_text(str(akhir[kunci]))
    hasil = {}
    for kunci, mp3 in klip.items():
        frame = frame_mp3(mp3)
        sampai = min(len(frame), akhir[kunci] + 1 + SISA_FRAME)
        hasil[kunci] = mp3[:frame[sampai - 1][0] + frame[sampai - 1][1]]
    return hasil


def tulis(nama: str, klip: dict):
    """klip: {kunci: MP3}. Kepala: {kunci: [mulai, panjang]}."""
    isi, data = {}, bytearray()
    for kunci, mp3 in klip.items():
        isi[kunci] = [len(data), len(mp3)]
        data += mp3
    kepala = json.dumps({"versi": 2, "format": "mp3", "klip": isi}, separators=(",", ":")).encode()
    (TUJUAN / nama).write_bytes(struct.pack("<I", len(kepala)) + kepala + data)
    print(f"{nama}: {len(klip)} klip, {(TUJUAN / nama).stat().st_size / 1e6:.2f} MB")


def main():
    TUJUAN.mkdir(parents=True, exist_ok=True)
    huruf = {h: e for h, e in EJAAN_HURUF.items()}
    huruf.update({k: EJAAN.get(k, k) for k in KATA_DEMO})
    kata = {k: EJAAN.get(k, k) for k in daftar_kata() if k not in huruf}
    suku = {f"-{a + v + z}": a + v + z for a in AWAL for v in VOKAL for z in AKHIR}  # awalan "-" = suku kata
    print(f"Membuat {len(huruf)} huruf, {len(kata)} kata, {len(suku)} suku kata (suara {SUARA})...")
    klip = potong_belakang(asyncio.run(buat_semua({**huruf, **kata, **suku})))
    tulis("huruf.bin", {k: klip[k] for k in huruf})
    tulis("kata.bin", {k: klip[k] for k in [*kata, *suku]})


if __name__ == "__main__":
    sys.exit(main())
