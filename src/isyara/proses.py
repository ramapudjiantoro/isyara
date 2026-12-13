"""Penghubung script kamera (rekam.py, jalankan.py) dengan launcher.

Launcher menjalankan script kamera sebagai PROSES TERPISAH. Kalau kamera atau MediaPipe
bermasalah, yang tertutup hanya jendela kamera; menu utama tetap hidup dan bisa menampilkan
pesan yang jelas. Hasil akhir script ditulis ke file JSON kecil (--hasil) yang dibaca launcher.
Analogi web: seperti backend yang mengirim response JSON {ok, pesan} ke frontend.
"""
import json
import traceback
from pathlib import Path

# Potongan pesan error teknis -> kalimat yang bisa dimengerti orang awam.
PESAN_RAMAH = [
    ("tidak bisa dibuka", "Kamera tidak bisa dibuka. Tutup aplikasi lain yang memakai kamera "
                          "(Zoom, Meet, WhatsApp, Kamera), lalu coba lagi. Kalau masih gagal, "
                          "ganti nomor kamera di Pengaturan."),
    ("Frame gagal dibaca", "Gambar dari kamera terputus. Cabut-pasang kamera (kalau kamera USB) "
                           "atau tutup aplikasi lain yang memakai kamera."),
    ("belum ada", "Model belum dilatih. Buka Kelola Isyarat lalu klik Latih Ulang."),
    ("versi fitur", "Model dibuat oleh versi Isyara yang lain. Buka Kelola Isyarat lalu klik Latih Ulang."),
]


def ramah(pesan: str) -> str:
    for potongan, kalimat in PESAN_RAMAH:
        if potongan.lower() in pesan.lower():
            return kalimat
    return pesan


def tulis_hasil(path, **data) -> None:
    if not path:
        return
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def baca_hasil(path) -> dict:
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def jalankan_aman(fungsi, path_hasil):
    """Panggil fungsi() (main script). Apa pun yang terjadi, tulis hasil {ok, pesan, ...}."""
    try:
        data = fungsi() or {}
        tulis_hasil(path_hasil, ok=True, **data)
    except SystemExit as e:
        if e.code not in (None, 0):
            tulis_hasil(path_hasil, ok=False, pesan=ramah(str(e.code)), teknis=str(e.code))
        raise
    except Exception as e:
        traceback.print_exc()  # masuk ke file log (launcher mengalihkan output ke log/)
        tulis_hasil(path_hasil, ok=False, pesan=ramah(str(e)), teknis=f"{type(e).__name__}: {e}")
        raise SystemExit(1)
