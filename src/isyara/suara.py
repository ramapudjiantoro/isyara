"""Suara Isyara: teks → file WAV (suara Windows Bahasa Indonesia) → diputar.

Cara kerja:
1. Setiap teks dibuat SEKALI menjadi file WAV di folder audio/ (cache).
   Pembuatnya PowerShell bawaan Windows + suara OneCore "Microsoft Andika" (id-ID).
   Tanpa library tambahan dan tanpa internet.
2. Saat aplikasi jalan, file WAV diputar dengan winsound (bawaan Python) secara
   async, jadi video tidak membeku (T07).
File di audio/ ikut diserahkan, sehingga laptop demo tidak wajib punya suara Indonesia.
"""
import base64
import hashlib
import os
import re
import subprocess
import sys
import threading
from pathlib import Path

from isyara import config

AUDIO = config.AUDIO
# Saat dijalankan dari launcher (tanpa jendela konsol), PowerShell jangan memunculkan jendela hitam.
_TANPA_JENDELA = getattr(subprocess, "CREATE_NO_WINDOW", 0)

# Script PowerShell 5.1: sintesis teks (dari env var) menjadi WAV (path dari env var).
# Teks dan path lewat environment variable supaya aman dari masalah tanda kutip.
_PS = r"""
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Runtime.WindowsRuntime
$asTaskGeneric = ([System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object {
    $_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1 -and
    $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1' })[0]
function Await($op, $type) {
    $t = $asTaskGeneric.MakeGenericMethod($type).Invoke($null, @($op))
    $t.Wait(-1) | Out-Null
    $t.Result
}
[Windows.Media.SpeechSynthesis.SpeechSynthesizer,Windows.Media.SpeechSynthesis,ContentType=WindowsRuntime] | Out-Null
[Windows.Storage.Streams.DataReader,Windows.Storage.Streams,ContentType=WindowsRuntime] | Out-Null
$voice = [Windows.Media.SpeechSynthesis.SpeechSynthesizer]::AllVoices |
    Where-Object { $_.Language -eq $env:ISYARA_BAHASA } | Select-Object -First 1
if (-not $voice) { Write-Error "Suara bahasa $($env:ISYARA_BAHASA) tidak ditemukan (T08)" }
$synth = New-Object Windows.Media.SpeechSynthesis.SpeechSynthesizer
$synth.Voice = $voice
$stream = Await ($synth.SynthesizeTextToStreamAsync($env:ISYARA_TEKS)) ([Windows.Media.SpeechSynthesis.SpeechSynthesisStream])
$size = [uint32]$stream.Size
$reader = New-Object Windows.Storage.Streams.DataReader($stream.GetInputStreamAt(0))
Await ($reader.LoadAsync($size)) ([uint32]) | Out-Null
$bytes = New-Object byte[] $size
$reader.ReadBytes($bytes)
[System.IO.File]::WriteAllBytes($env:ISYARA_OUT, $bytes)
"""


def nama_berkas(teks: str) -> str:
    """Nama file WAV yang stabil untuk sebuah teks: slug + 8 karakter hash."""
    slug = re.sub(r"[^a-z0-9]+", "-", teks.lower()).strip("-")[:40] or "teks"
    kode = hashlib.sha1(teks.encode("utf-8")).hexdigest()[:8]
    return f"{slug}_{kode}.wav"


def _wav_valid(path: Path) -> bool:
    return path.is_file() and path.stat().st_size > 44 and path.read_bytes()[:4] == b"RIFF"


def buat_wav(teks: str, folder: Path = AUDIO, bahasa: str = "id-ID") -> Path:
    """Kembalikan path WAV untuk teks. Dibuat lewat PowerShell kalau belum ada di cache."""
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / nama_berkas(teks)
    if _wav_valid(path):
        return path
    if not sys.platform.startswith("win"):
        raise RuntimeError("Pembuatan suara hanya bisa di Windows")
    script = base64.b64encode(_PS.encode("utf-16-le")).decode("ascii")
    env = dict(os.environ, ISYARA_TEKS=teks, ISYARA_OUT=str(path), ISYARA_BAHASA=bahasa)
    hasil = subprocess.run(
        ["powershell", "-NoProfile", "-NonInteractive", "-EncodedCommand", script],
        env=env, capture_output=True, text=True, timeout=60, creationflags=_TANPA_JENDELA,
    )
    if hasil.returncode != 0 or not _wav_valid(path):
        pesan = (hasil.stderr or hasil.stdout).strip()[-500:]
        raise RuntimeError(f"Gagal membuat suara untuk '{teks}': {pesan}")
    return path


def siapkan_semua(daftar_teks) -> list:
    """Buat WAV untuk semua kosakata di depan (dipanggil sekali sebelum aplikasi jalan)."""
    return [buat_wav(t) for t in daftar_teks]


def siapkan(daftar_teks, folder: Path = AUDIO) -> tuple:
    """Seperti siapkan_semua, tapi satu teks gagal TIDAK mematikan suara yang lain.

    Kembalikan ({teks: path WAV} yang berhasil, [teks yang gagal]). Contoh: laptop tanpa suara
    Indonesia tetap bisa memutar huruf dari audio/ bawaan, hanya kata baru yang tanpa suara.
    """
    berhasil, gagal = {}, []
    for t in dict.fromkeys(daftar_teks):
        try:
            berhasil[t] = buat_wav(t, folder)
        except Exception:  # suara opsional: dicatat, aplikasi jalan terus
            gagal.append(t)
    return berhasil, gagal


def ada_suara_indonesia(bahasa: str = "id-ID") -> bool:
    """True kalau Windows punya suara bahasa Indonesia (syarat membuat WAV kata baru, T08)."""
    if not sys.platform.startswith("win"):
        return False
    perintah = ("Add-Type -AssemblyName System.Runtime.WindowsRuntime;"
                "[Windows.Media.SpeechSynthesis.SpeechSynthesizer,Windows.Media.SpeechSynthesis,"
                "ContentType=WindowsRuntime] | Out-Null;"
                "[Windows.Media.SpeechSynthesis.SpeechSynthesizer]::AllVoices | ForEach-Object { $_.Language }")
    try:
        hasil = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", perintah],
                               capture_output=True, text=True, timeout=30, creationflags=_TANPA_JENDELA)
    except Exception:
        return False
    return bahasa.lower() in hasil.stdout.lower()


def putar(path: Path, tunggu: bool = False) -> None:
    """Putar WAV. Default async: langsung kembali, video tidak membeku."""
    import winsound  # bawaan Python, khusus Windows

    flag = winsound.SND_FILENAME | (0 if tunggu else winsound.SND_ASYNC)
    winsound.PlaySound(str(path), flag)


def ucapkan(teks: str, tunggu: bool = False) -> None:
    """Satu langkah: pastikan WAV ada, lalu putar."""
    putar(buat_wav(teks), tunggu=tunggu)


_kunci = threading.Lock()  # satu per satu: dua thread tidak membuat file WAV yang sama bersamaan


def ucapkan_latar(teks: str, folder: Path = AUDIO, saat_gagal=print) -> threading.Thread:
    """Buat WAV (kalau belum ada, ±1 detik) lalu putar, di THREAD TERPISAH.

    Dipakai untuk kata hasil ejaan yang belum punya WAV: kalau dibuat di loop utama,
    video membeku ±1 detik. Kata yang sama berikutnya langsung diambil dari cache audio/.
    """
    def kerja():
        with _kunci:
            try:
                putar(buat_wav(teks, folder))
            except Exception as e:  # suara opsional: aplikasi tetap jalan
                saat_gagal(f"[PERINGATAN] Suara '{teks}' gagal: {e}")

    t = threading.Thread(target=kerja, daemon=True)
    t.start()
    return t
