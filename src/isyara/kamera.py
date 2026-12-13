"""Membuka webcam."""
import sys

import cv2


def buka_kamera(indeks: int):
    """Buka kamera berdasarkan indeks. Di Windows memakai DirectShow (lebih cepat terbuka)."""
    if sys.platform.startswith("win"):
        cap = cv2.VideoCapture(indeks, cv2.CAP_DSHOW)
    else:
        cap = cv2.VideoCapture(indeks)
    if not cap.isOpened():
        raise RuntimeError(
            f"Kamera {indeks} tidak bisa dibuka. Tutup Zoom/Meet/WA yang memakai kamera, "
            "lalu coba indeks lain (0, 1, 2). Lihat troubleshooting T06."
        )
    return cap


def baca_frame(cap):
    """Ambil satu frame dan cerminkan (seperti cermin), atau None kalau gagal.

    Semua script yang merekam atau mengenali isyarat WAJIB memakai fungsi ini,
    supaya data latih dan data saat aplikasi jalan selalu dari sudut yang sama.
    Dengan frame dicerminkan, label tangan Left/Right dari MediaPipe juga sesuai.
    """
    ok, frame = cap.read()
    if not ok or frame is None:
        return None
    return cv2.flip(frame, 1)
