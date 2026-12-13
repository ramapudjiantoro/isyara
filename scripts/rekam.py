"""Tool rekam data isyarat (mode terpandu: isyarat demi isyarat).

Pemakaian:
    python scripts/rekam.py --penanda S01                       # SIBI, huruf A-Z, 3 sesi per huruf
    python scripts/rekam.py --penanda S01 --huruf M-P           # hanya huruf M, N, O, P
    python scripts/rekam.py --penanda S01 --huruf A,E,K --sesi 2
    python scripts/rekam.py --penanda S01 --huruf SPASI,HAPUS   # pose perintah (spasi & hapus)
    python scripts/rekam.py --penanda S01 --label K001          # isyarat KATA (ID dari Kelola Isyarat)
    python scripts/rekam.py --sistem bisindo --penanda S01      # BISINDO A-Z (1 atau 2 tangan)
    python scripts/rekam.py --ringkasan                         # jumlah data per isyarat & penanda

Tombol (klik mouse di jendela, atau keyboard):
    Rekam (SPASI)     = rekam satu sesi (hitung mundur 3 detik, lalu --jumlah frame)
    Berikutnya (n)    = lompat ke isyarat berikutnya     Sebelumnya (b) = kembali
    Batal             = batalkan sesi yang sedang direkam (tidak disimpan)
    Selesai (q)       = keluar (atau tutup jendela dengan X)
Setiap isyarat otomatis pindah ke isyarat berikutnya setelah --sesi sesi selesai.
Kalau semua selesai, jendela menutup sendiri setelah beberapa detik.
"""
import argparse
import time

import _path  # noqa: F401
import cv2
import mediapipe as mp

from isyara import config, dataset, kosakata, proses
from isyara.fitur import tangan_terbaca
from isyara.kamera import baca_frame, buka_kamera
from isyara.pemandu import BERGERAK, PETUNJUK_PERINTAH, Pemandu, urai_huruf
from isyara.tombol import PapanTombol, jendela_ditutup, skala_muat

HIJAU, MERAH, KUNING, PUTIH = (0, 200, 0), (0, 0, 230), (0, 220, 255), (255, 255, 255)
JUDUL = "Isyara - Rekam"
TUTUP_OTOMATIS = 4  # detik setelah semua sesi selesai


def tulis(frame, teks, y, warna=PUTIH, skala=0.7, x=12):
    cv2.putText(frame, teks, (x, y), cv2.FONT_HERSHEY_SIMPLEX, skala, (0, 0, 0), 5, cv2.LINE_AA)
    cv2.putText(frame, teks, (x, y), cv2.FONT_HERSHEY_SIMPLEX, skala, warna, 2, cv2.LINE_AA)


def cetak_ringkasan(sistem: str):
    data = dataset.ringkasan(sistem)
    print(f"\n=== Ringkasan data {sistem.upper()} ===")
    if not data:
        print("Belum ada rekaman.")
        return
    teks_kata = kosakata.peta_teks(sistem)
    for label, per_penanda in sorted(data.items()):
        rincian = ", ".join(f"{p}: {n}" for p, n in sorted(per_penanda.items()))
        nama = f"{label} ({teks_kata[label]})" if label in teks_kata else label
        print(f"{nama:<6} total {sum(per_penanda.values()):>5} frame  ({rincian})")
    kurang = [h for h in dataset.HURUF if h not in data]
    print(f"Huruf terekam: {26 - len(kurang)}/26" + (f" | belum: {', '.join(kurang)}" if kurang else ""))
    print("Pose perintah: " + ", ".join(f"{k} {'ada' if k in data else 'BELUM'}" for k in config.PERINTAH))


def urai_label(teks: str, sistem: str) -> list:
    """'K001,K002' (ID kata dari kosakata) atau huruf/perintah -> daftar ID yang valid."""
    kata = kosakata.muat(sistem)
    hasil = []
    for bagian in teks.upper().replace(" ", "").split(","):
        if bagian in kata or bagian in kosakata.BAWAAN:
            hasil.append(bagian)
        elif bagian:
            raise ValueError(f"Isyarat '{bagian}' tidak ada di kosakata {sistem.upper()}")
    if not hasil:
        raise ValueError("Daftar isyarat kosong")
    return list(dict.fromkeys(hasil))


def rekam(args) -> dict:
    sistem = dataset.cek_sistem(args.sistem)
    penanda = dataset.cek_penanda(args.penanda)
    daftar = urai_label(args.label, sistem) if args.label else urai_huruf(args.huruf)
    pemandu = Pemandu(daftar, args.sesi)
    teks_kata = kosakata.peta_teks(sistem)
    tersimpan = {}  # {ID: jumlah sesi tersimpan di run ini}

    hands = mp.solutions.hands.Hands(
        max_num_hands=config.MAKS_TANGAN[sistem], min_detection_confidence=config.CONFIDENCE_DETEKSI
    )
    gambar = mp.solutions.drawing_utils
    cap = buka_kamera(args.kamera)
    cv2.namedWindow(JUDUL, cv2.WINDOW_NORMAL)
    papan = PapanTombol(JUDUL)

    status, mulai_hitung, selesai_sejak = "siap", 0.0, None
    titik_sesi, tangan_sesi, pesan = [], [], ""
    while True:
        frame = baca_frame(cap)
        if frame is None:
            raise RuntimeError("Frame gagal dibaca. Kamera terputus? (T06)")
        hasil = hands.process(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
        titik, sisi = tangan_terbaca(hasil, sistem)
        n_tangan = len(titik)
        ada_tangan = n_tangan > 0
        if hasil.multi_hand_landmarks:
            for t in hasil.multi_hand_landmarks:
                gambar.draw_landmarks(frame, t, mp.solutions.hands.HAND_CONNECTIONS)

        tinggi, lebar = frame.shape[:2]
        huruf = pemandu.huruf
        nama = teks_kata.get(huruf, huruf)  # kata: tampilkan teksnya (HALO), bukan ID-nya (K001)
        skala_besar = skala_muat(nama, lebar // 2, 3.0 if len(nama) == 1 else 1.4)
        lebar_teks = cv2.getTextSize(nama, cv2.FONT_HERSHEY_SIMPLEX, skala_besar, 2)[0][0]
        tulis(frame, nama, 95, KUNING, skala_besar, x=lebar - lebar_teks - 25)
        jenis = {"perintah": "pose", "kata": "isyarat"}.get(kosakata.jenis(huruf), "huruf")
        tulis(frame, f"{sistem.upper()} | {penanda} | {jenis} {pemandu.indeks + 1}/{len(pemandu.daftar)}"
                     f" | sesi {pemandu.sesi_sekarang}/{pemandu.sesi_per_huruf}", 28, KUNING, 0.6)

        if status == "siap":
            if pemandu.semua_selesai:
                selesai_sejak = selesai_sejak or time.time()
                sisa = TUTUP_OTOMATIS - int(time.time() - selesai_sejak)
                tulis(frame, f"SEMUA SELESAI. Menutup dalam {max(sisa, 0)} detik...", 60, HIJAU)
                if sisa <= 0:
                    break
            else:
                tulis(frame, f"Bentuk {jenis} {nama}, lalu klik Rekam", 60)
                tulis(frame, pemandu.petunjuk_variasi, 90, PUTIH, 0.55)
                if huruf in BERGERAK.get(sistem, set()):
                    tulis(frame, f"{huruf} aslinya bergerak: tahan POSE AKHIRNYA", 118, KUNING, 0.55)
                elif huruf in PETUNJUK_PERINTAH:
                    tulis(frame, PETUNJUK_PERINTAH[huruf], 118, KUNING, 0.55)
                elif kosakata.jenis(huruf) == "kata":
                    tulis(frame, "Isyarat diam (statis): tahan posenya selama merekam", 118, KUNING, 0.55)
            if pesan:
                tulis(frame, pesan, 150, HIJAU, 0.55)
            if not ada_tangan:
                tulis(frame, "Tangan belum terlihat", 180, MERAH, 0.6)
            elif config.MAKS_TANGAN[sistem] > 1:
                tulis(frame, f"Tangan terlihat: {n_tangan}", 180, HIJAU if n_tangan == 2 else KUNING, 0.6)
            tombol = [("rekam", "Rekam (SPASI)", True), ("mundur", "< Sebelumnya"),
                      ("lanjut", "Berikutnya >"), ("keluar", "Selesai")]
            if pemandu.semua_selesai:
                tombol = [("keluar", "Tutup sekarang", True)]
        elif status == "hitung":
            sisa = 3 - int(time.time() - mulai_hitung)
            tulis(frame, f"Siapkan {jenis} {nama}... {sisa}", 70, KUNING, 1.1)
            if sisa <= 0:
                status, titik_sesi, tangan_sesi = "rekam", [], []
            tombol = [("batal", "Batal", True)]
        else:  # status == "rekam"
            if ada_tangan:  # semua tangan yang terlihat (SIBI maks 1, BISINDO maks 2)
                titik_sesi.append(titik)
                tangan_sesi.append(sisi)
            tulis(frame, f"MEREKAM {nama}: {len(titik_sesi)}/{args.jumlah}  (tangan: {n_tangan})", 70, MERAH, 1.0)
            tulis(frame, "Tahan bentuknya; geser & putar sedikit", 105)
            tombol = [("batal", "Batal", True)]
            if len(titik_sesi) >= args.jumlah:
                path = dataset.simpan(titik_sesi, huruf, penanda, tangan_sesi, sistem=sistem,
                                      rasio=tinggi / lebar)  # rasio kamera ikut disimpan (fitur.normalisasi)
                print(f"Tersimpan: {path}")
                tersimpan[huruf] = tersimpan.get(huruf, 0) + 1
                pindah = pemandu.selesai_satu_sesi()
                berikut = teks_kata.get(pemandu.huruf, pemandu.huruf)
                pesan = f"Tersimpan {nama} sesi {tersimpan[huruf]}" + (f" -> lanjut {berikut}" if pindah else "")
                status = "siap"

        papan.gambar(frame, tombol, tinggi - 12)
        cv2.imshow(JUDUL, frame)
        tekan = cv2.waitKey(1) & 0xFF
        klik = papan.ambil()
        if tekan == ord("q") or klik == "keluar" or jendela_ditutup(JUDUL):
            break
        if status == "siap":
            if (tekan == ord(" ") or klik == "rekam") and not pemandu.semua_selesai:
                status, mulai_hitung, pesan = "hitung", time.time(), ""
            elif tekan == ord("n") or klik == "lanjut":
                pemandu.lanjut()
                pesan = ""
            elif tekan == ord("b") or klik == "mundur":
                pemandu.mundur()
                pesan = ""
        elif klik == "batal" or tekan == 27:  # 27 = ESC
            status, titik_sesi, tangan_sesi, pesan = "siap", [], [], "Sesi dibatalkan, tidak disimpan."

    cap.release()
    cv2.destroyAllWindows()
    if status == "rekam" and titik_sesi:
        print(f"Sesi terakhir dibatalkan ({len(titik_sesi)} frame tidak disimpan).")
    cetak_ringkasan(sistem)
    return {"tersimpan": tersimpan, "semua_selesai": pemandu.semua_selesai}


def main():
    p = argparse.ArgumentParser(description="Rekam landmark tangan, isyarat demi isyarat.")
    p.add_argument("--sistem", default="sibi", help="sibi (default) atau bisindo")
    p.add_argument("--penanda", help="kode orang yang memperagakan: S01, S02, ...")
    p.add_argument("--huruf", default="A-Z", help="mis. A-Z, M-P, atau A,E,K (default A-Z)")
    p.add_argument("--label", help="ID isyarat dari kosakata, mis. K001 atau K001,K002 (menggantikan --huruf)")
    p.add_argument("--sesi", type=int, default=3, help="sesi per isyarat (default 3)")
    p.add_argument("--jumlah", type=int, default=100, help="frame per sesi (default 100)")
    p.add_argument("--kamera", type=int, default=config.KAMERA_DEFAULT)
    p.add_argument("--ringkasan", action="store_true", help="tampilkan jumlah data lalu keluar")
    p.add_argument("--hasil", help="(dipakai launcher) file JSON untuk hasil akhir")
    args = p.parse_args()

    if args.ringkasan:
        cetak_ringkasan(dataset.cek_sistem(args.sistem))
        return
    if not args.penanda:
        p.error("--penanda wajib diisi (mis. --penanda S01)")
    proses.jalankan_aman(lambda: rekam(args), args.hasil)


if __name__ == "__main__":
    main()
