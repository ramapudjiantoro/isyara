"""Smoke test: kamera menyala dan MediaPipe menggambar titik tangan.

Jalankan:  python scripts/cek_kamera.py --kamera 0
Keluar:    tekan q, klik tombol Tutup, atau tutup jendela dengan X
"""
import argparse

import _path  # noqa: F401
import cv2
import mediapipe as mp

from isyara import config, proses
from isyara.kamera import baca_frame, buka_kamera
from isyara.tombol import PapanTombol, jendela_ditutup

JUDUL = "Cek Kamera"


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--kamera", type=int, default=config.KAMERA_DEFAULT)
    p.add_argument("--hasil", help="(dipakai launcher) file JSON untuk hasil akhir")
    args = p.parse_args()
    proses.jalankan_aman(lambda: cek(args), args.hasil)


def cek(args):
    hands = mp.solutions.hands.Hands(
        max_num_hands=2, min_detection_confidence=config.CONFIDENCE_DETEKSI
    )
    gambar = mp.solutions.drawing_utils
    cap = buka_kamera(args.kamera)
    cv2.namedWindow(JUDUL, cv2.WINDOW_NORMAL)
    papan = PapanTombol(JUDUL)

    while True:
        frame = baca_frame(cap)
        if frame is None:
            raise RuntimeError("Frame gagal dibaca. Kamera terputus? (T06)")
        hasil = hands.process(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
        jumlah = 0
        if hasil.multi_hand_landmarks:
            for tangan in hasil.multi_hand_landmarks:
                gambar.draw_landmarks(frame, tangan, mp.solutions.hands.HAND_CONNECTIONS)
            jumlah = len(hasil.multi_hand_landmarks)
        cv2.putText(frame, f"Tangan terdeteksi: {jumlah}", (10, 30),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0), 2)
        papan.gambar(frame, [("q", "Tutup", True)], frame.shape[0] - 12)
        cv2.imshow(JUDUL, frame)
        if cv2.waitKey(1) & 0xFF == ord("q") or papan.ambil() == "q" or jendela_ditutup(JUDUL):
            break

    cap.release()
    cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
