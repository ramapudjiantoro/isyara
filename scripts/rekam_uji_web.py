"""Rekam bahan uji paritas web: apakah MediaPipe versi browser membaca tangan sama dengan versi Python?

Jalankan:  python scripts/rekam_uji_web.py                    (SIBI, 30 detik)
           python scripts/rekam_uji_web.py --sistem bisindo --detik 30

Peragakan beberapa huruf berganti-ganti (tahan tiap huruf ±2 detik). Tekan q untuk berhenti lebih awal.
Hasil di data/uji_web/<sistem>_<waktu>/ (TIDAK ikut repo karena ada wajah perekam):
- f0001.png ...  : frame yang sudah dicerminkan, persis yang dibaca MediaPipe Python
- python.json    : per frame: titik tangan, sisi Left/Right, tebakan + keyakinan dari Python
- daftar.json    : daftar gambar (dipakai web/uji.html dan mode tiruan web/index.html?tiruan=...)
Lalu buka http://localhost:8765/web/uji.html?folder=../data/uji_web/<nama folder> untuk membandingkan.
"""
import argparse
import json
import time
from datetime import datetime

import _path  # noqa: F401
import cv2
import mediapipe as mp

from isyara import config, dataset, model
from isyara.fitur import tangan_terbaca
from isyara.kamera import baca_frame, buka_kamera

SETIAP = 3  # simpan 1 dari setiap 3 frame (cukup bervariasi, tidak terlalu banyak berkas)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--sistem", default="sibi")
    p.add_argument("--detik", type=float, default=30)
    p.add_argument("--kamera", type=int, default=config.KAMERA_DEFAULT)
    args = p.parse_args()
    sistem = dataset.cek_sistem(args.sistem)
    pengenal = model.muat(sistem)["model"]
    folder = config.DATA / "data" / "uji_web" / f"{sistem}_{datetime.now():%Y%m%d_%H%M%S}"
    folder.mkdir(parents=True)

    cap = buka_kamera(args.kamera)
    detektor = mp.solutions.hands.Hands(max_num_hands=config.MAKS_TANGAN[sistem],
                                        min_detection_confidence=config.CONFIDENCE_DETEKSI)
    catatan, gambar, n, mulai = [], [], 0, time.perf_counter()
    while time.perf_counter() - mulai < args.detik:
        frame = baca_frame(cap)
        if frame is None:
            raise RuntimeError("Frame gagal dibaca. Kamera terputus? (T06)")
        hasil = detektor.process(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
        tangan, sisi = tangan_terbaca(hasil, sistem)
        label, yakin = (None, 0.0)
        if tangan:
            label, yakin = model.tebak(pengenal, tangan, sistem, frame.shape[0] / frame.shape[1], sisi)
        if n % SETIAP == 0:
            nama = f"f{len(gambar) + 1:04d}.png"
            ok, isi = cv2.imencode(".png", frame)
            (folder / nama).write_bytes(isi.tobytes())
            gambar.append(nama)
            catatan.append({"gambar": nama, "tangan": [t.round(6).tolist() for t in tangan], "sisi": sisi,
                            "label": label, "yakin": round(yakin, 4)})
        n += 1
        tampil = frame.copy()
        sisa = args.detik - (time.perf_counter() - mulai)
        cv2.putText(tampil, f"{sistem.upper()}  {label or '-'}  {yakin:.0%}   sisa {sisa:.0f} dtk  (q = berhenti)",
                    (12, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (45, 212, 191), 2, cv2.LINE_AA)
        cv2.imshow("Rekam uji web", tampil)
        if cv2.waitKey(1) & 0xFF == ord("q"):
            break
    cap.release()
    cv2.destroyAllWindows()
    tinggi, lebar = frame.shape[:2]
    (folder / "python.json").write_text(json.dumps({"sistem": sistem, "lebar": lebar, "tinggi": tinggi,
                                                    "frame": catatan}), encoding="utf-8")
    (folder / "daftar.json").write_text(json.dumps({"sistem": sistem, "gambar": gambar}), encoding="utf-8")
    terbaca = sum(1 for c in catatan if c["tangan"])
    print(f"Tersimpan {len(gambar)} gambar ({terbaca} dengan tangan) di {folder}")
    print(f"Buka: http://localhost:8765/web/uji.html?folder=../data/uji_web/{folder.name}")


if __name__ == "__main__":
    main()
