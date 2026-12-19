"""Aplikasi Isyara: webcam -> huruf/kata -> subtitle + suara.

Jalankan:  python scripts/jalankan.py                     (mulai di SIBI)
           python scripts/jalankan.py --sistem bisindo     (mulai di BISINDO)
           python scripts/jalankan.py --tanpa-suara --kamera 1 --layar-penuh

Pose perintah (kalau sudah direkam & dilatih, lihat docs/03-kosakata.md):
    pose SPASI         = tambah spasi, lalu SELURUH kalimat sejauh ini dibaca ulang ("halo", "halo namaku")
    pose HAPUS (tos)   = hapus huruf terakhir (atau satu isyarat kata utuh)
Isyarat KATA (dibuat lewat Kelola Isyarat) langsung ditulis utuh dan diucapkan.

Tombol di panel bawah (klik mouse, atau keyboard):
    Mode (m)        = ganti SIBI <-> BISINDO      Spasi (SPASI)   = sama dengan pose SPASI
    Hapus (BACKSPACE) = sama dengan pose HAPUS    Bersihkan (c)   = kosongkan subtitle
    Suara (s)       = suara nyala/mati            Contekan (h)    = gambar abjad mode aktif
    Layar (f)       = layar penuh nyala/mati      Keluar (q)      = keluar (atau tutup jendela dengan X)
    Kamera (k)      = kamera mati/nyala (saat mati, webcam benar-benar dilepas; subtitle tetap; v2.0)
    Deteksi (d)     = deteksi tangan mati/nyala; kamera TETAP menyala, MediaPipe & model berhenti (v2.0.3)
Tampilan (font, panel, contekan) digambar oleh src/isyara/tampilan.py.
"""
import argparse
import time

import _path  # noqa: F401
import cv2
import mediapipe as mp
import numpy as np

from isyara import config, dataset, fitur, kosakata, model, proses, suara
from isyara.fitur import tangan_terbaca
from isyara.kamera import baca_frame, buka_kamera
from isyara.penyaring import PemantauGerak, Penyaring, Perangkai
from isyara.tampilan import Keadaan, Tampilan, Tombol
from isyara.tombol import PapanTombol, jendela_ditutup

JUDUL = "Isyara"


def daftar_tombol(sistem: str, lain: str, suara_nyala: bool, contekan: bool, kamera: bool = True,
                  deteksi: bool = True) -> tuple:
    """Tombol di panel bawah. Kode = tombol keyboard yang sama (klik dan keyboard menjalankan hal yang sama)."""
    return (
        Tombol("m", f"Ke {lain.upper()}" if lain != sistem else sistem.upper(), "M", ikon="ganti"),
        Tombol(" ", "Spasi", "Space", ikon="spasi"),
        Tombol("hapus", "Hapus", "Bksp", ikon="hapus"),
        Tombol("c", "Bersihkan", "C", ikon="bersihkan"),
        Tombol("k", "Kamera" if kamera else "Kamera mati", "K", "aktif" if kamera else "biasa",
               "kamera" if kamera else "kamera_mati"),
        Tombol("d", "Deteksi" if deteksi else "Deteksi mati", "D", "aktif" if deteksi else "biasa",
               "deteksi" if deteksi else "deteksi_mati"),
        Tombol("s", "Suara" if suara_nyala else "Bisu", "S", "aktif" if suara_nyala else "biasa",
               "suara" if suara_nyala else "bisu"),
        Tombol("h", "Contekan", "H", "aktif" if contekan else "biasa", "contekan"),
        Tombol("f", "Layar penuh", "F", ikon="layar"),
        Tombol("q", "Keluar", "Q", "bahaya", "keluar"),
    )


def yang_diucapkan(labels, teks_kata: dict) -> list:
    """Teks yang perlu WAV: huruf apa adanya ('A'), kata dalam huruf kecil ('halo').
    Pose perintah (SPASI/HAPUS) tidak dibuatkan suara; suara kata ejaan dibuat saat dibutuhkan."""
    hasil = []
    for l in labels:
        if l in config.PERINTAH:
            continue
        hasil.append(teks_kata[l].lower() if l in teks_kata else l)
    return hasil


def siapkan_suara(labels, teks_kata: dict | None = None):
    """Buat WAV untuk setiap huruf & kata (sekali saja; berikutnya dari cache).
    Satu kata gagal tidak mematikan suara yang lain. None kalau tidak ada satu pun yang berhasil."""
    daftar = yang_diucapkan(labels, teks_kata or {})
    print(f"Menyiapkan suara {len(daftar)} isyarat (yang belum ada ±1 detik per isyarat)...")
    wav, gagal = suara.siapkan(daftar)
    if gagal:
        print(f"[PERINGATAN] Suara tidak bisa dibuat untuk: {', '.join(gagal)} (suara Indonesia "
              "belum terpasang di Windows? T08). Isyarat lain tetap bersuara.")
    return wav or None


def bunyikan(kejadian, wav):
    """Huruf/kata isyarat -> WAV yang sudah siap. Kata hasil ejaan -> diucapkan di thread latar."""
    if kejadian is None or wav is None:
        return
    if kejadian.jenis == "huruf" and kejadian.teks in wav:
        suara.putar(wav[kejadian.teks])  # async: video tidak membeku (T07)
    elif kejadian.jenis == "kata":
        kata = kejadian.teks.lower()
        if kata in wav:
            suara.putar(wav[kata])
        else:
            suara.ucapkan_latar(kata)
    elif kejadian.jenis == "spasi":
        suara.ucapkan_latar(kejadian.teks.lower())  # huruf kecil: dibaca sebagai kata, bukan dieja


def muat_model(sistem_awal: str) -> dict:
    """Muat model setiap sistem yang sudah dilatih. Sistem awal wajib ada."""
    paket = {}
    for sistem in dataset.SISTEM:
        try:
            paket[sistem] = model.muat(sistem)
        except FileNotFoundError:
            continue
        pengenal = paket[sistem]["model"]
        perintah = [c for c in pengenal.classes_ if c in config.PERINTAH]
        akurasi = paket[sistem].get("akurasi")
        print(f"Model {sistem.upper()} dimuat: {len(pengenal.classes_) - len(perintah)} isyarat"
              f" + pose {', '.join(perintah) or '(belum ada SPASI/HAPUS, pakai tombol)'}, akurasi uji "
              f"{f'{akurasi:.1%}' if akurasi is not None else '-'} ({paket[sistem].get('jenis_uji', '-')})")
    if sistem_awal not in paket:
        if not paket:
            raise SystemExit("Model belum ada. Latih dulu: python scripts/latih.py")
        sistem_awal = next(iter(paket))
        print(f"Model yang diminta belum ada, mulai di {sistem_awal.upper()}.")
    paket["_awal"] = sistem_awal
    return paket


def sistem_berikutnya(sekarang: str, tersedia) -> str:
    """Tombol m: pindah ke sistem berikutnya yang modelnya ada (SIBI -> BISINDO -> SIBI)."""
    urutan = [s for s in dataset.SISTEM if s in tersedia]
    return urutan[(urutan.index(sekarang) + 1) % len(urutan)]


def jalankan(args) -> dict:
    sistem = dataset.cek_sistem(args.sistem)
    paket = muat_model(sistem)
    sistem = paket.pop("_awal")
    teks_kata = {s: kosakata.peta_teks(s) for s in paket}  # {sistem: {ID kata: teks}}
    semua_label = sorted({str(c) for pk in paket.values() for c in pk["model"].classes_})
    semua_kata = {i: t for peta in teks_kata.values() for i, t in peta.items()}
    wav = None if args.tanpa_suara else siapkan_suara(semua_label, semua_kata)
    suara_nyala = wav is not None

    # Satu detektor per sistem: SIBI membaca 1 tangan, BISINDO 2 tangan (dibuat saat pertama dipakai).
    detektor = {}
    gambar = mp.solutions.drawing_utils
    cap = buka_kamera(args.kamera)
    penyaring, perangkai = Penyaring(), Perangkai(teks_kata=teks_kata[sistem])
    # Per sistem: apakah tangan sudah DIAM (batas dari kalibrasi model; model lama tanpa batas = selalu diam).
    pemantau = {s: PemantauGerak(pk.get("batas_gerak")) for s, pk in paket.items()}
    cv2.namedWindow(JUDUL, cv2.WINDOW_NORMAL)
    papan = PapanTombol(JUDUL)
    tampilan, contekan = Tampilan(), False
    layar_penuh, waktu_lalu, fps = False, time.perf_counter(), 0.0
    pesan, pesan_sampai = "", 0.0
    depan_sampai = None  # jendela dipaksa di depan sampai detik ini (frame pertama)
    kamera_nyala, layar_mati = True, None  # tombol k: saat mati, webcam dilepas dan video diganti layar gelap
    deteksi_nyala = True  # tombol d: saat mati, video tetap tampil tapi MediaPipe & model tidak dijalankan
    if args.layar_penuh:
        layar_penuh = True
        cv2.setWindowProperty(JUDUL, cv2.WND_PROP_FULLSCREEN, cv2.WINDOW_FULLSCREEN)

    while True:
        label, yakin, status = None, 0.0, ""
        if kamera_nyala and not deteksi_nyala:
            frame = baca_frame(cap)  # deteksi mati: video tetap tampil, MediaPipe & model tidak dijalankan
            if frame is None:
                raise RuntimeError("Frame gagal dibaca. Kamera terputus? (T06)")
        elif kamera_nyala:
            frame = baca_frame(cap)
            if frame is None:
                raise RuntimeError("Frame gagal dibaca. Kamera terputus? (T06)")
            if sistem not in detektor:
                detektor[sistem] = mp.solutions.hands.Hands(
                    max_num_hands=config.MAKS_TANGAN[sistem], min_detection_confidence=config.CONFIDENCE_DETEKSI
                )
            hasil = detektor[sistem].process(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))

            if hasil.multi_hand_landmarks:
                for tangan in hasil.multi_hand_landmarks:
                    gambar.draw_landmarks(frame, tangan, mp.solutions.hands.HAND_CONNECTIONS)
            semua_tangan, sisi = tangan_terbaca(hasil, sistem)
            rasio = frame.shape[0] / frame.shape[1]  # tinggi/lebar kamera ini (16:9 = 0,5625; 4:3 = 0,75)
            diam = pemantau[sistem].tambah(fitur.bentuk_tangan(semua_tangan, rasio) if semua_tangan else [])
            if semua_tangan:
                label, yakin = model.tebak(paket[sistem]["model"], semua_tangan, sistem, rasio, sisi)
                if kosakata.jenis(label) == "kata" and label not in teks_kata[sistem]:
                    label, yakin = None, 0.0  # kata sudah dihapus, tapi model belum dilatih ulang
                elif not diam:
                    status = "gerak"  # pose belum jadi / sedang berganti huruf (T37)
            stabil = penyaring.tambah(label, 0.0 if status else yakin)  # frame saat tangan bergerak tidak dihitung
            kejadian = perangkai.tambah(stabil)
            if suara_nyala:
                bunyikan(kejadian, wav)
        else:
            frame = layar_mati.copy()  # kamera mati: tidak membaca webcam dan tidak menjalankan MediaPipe
            time.sleep(0.03)  # ±30 putaran per detik cukup untuk tombol & keyboard, hemat CPU

        sekarang = time.perf_counter()
        fps = 0.9 * fps + 0.1 / max(sekarang - waktu_lalu, 1e-6) if kamera_nyala else 0.0
        waktu_lalu = sekarang
        keadaan = Keadaan(
            sistem=sistem, subtitle=perangkai.teks,
            tombol=daftar_tombol(sistem, sistem_berikutnya(sistem, paket), suara_nyala, contekan, kamera_nyala,
                                 deteksi_nyala),
            label=None if label is None else teks_kata[sistem].get(label, label), yakin=yakin, fps=fps,
            pesan=pesan if sekarang < pesan_sampai else "", contekan=contekan, status=status, kamera=kamera_nyala,
            deteksi=deteksi_nyala,
        )
        kanvas = tampilan.susun(frame, keadaan, papan.mouse)
        papan.atur(tampilan.kotak)

        if depan_sampai is None:
            # Frame pertama: paksa jendela ke depan (jangan tertutup menu), lalu lepas setelah 2 detik.
            cv2.setWindowProperty(JUDUL, cv2.WND_PROP_TOPMOST, 1)
            depan_sampai = sekarang + 2.0
        elif depan_sampai and sekarang > depan_sampai:
            cv2.setWindowProperty(JUDUL, cv2.WND_PROP_TOPMOST, 0)
            depan_sampai = 0.0
        cv2.imshow(JUDUL, kanvas)
        tekan = cv2.waitKey(1) & 0xFF
        klik = papan.ambil()
        if jendela_ditutup(JUDUL) and not layar_penuh:
            break
        tombol = 8 if klik == "hapus" else (ord(klik) if klik else tekan)  # klik = tombol keyboard yang sama
        if tombol == ord("q"):
            break
        elif tombol == ord(" "):
            kejadian = perangkai.spasi()
            if suara_nyala:
                bunyikan(kejadian, wav)
        elif tombol == 8:  # BACKSPACE
            perangkai.hapus()
        elif tombol == ord("c"):
            perangkai.bersihkan()
        elif tombol == ord("s"):
            if wav is not None:
                suara_nyala = not suara_nyala
            else:
                pesan, pesan_sampai = "Suara tidak tersedia di laptop ini", sekarang + 2.0
        elif tombol == ord("m"):
            baru = sistem_berikutnya(sistem, paket)
            if baru == sistem:
                pesan = "Model sistem lain belum dilatih"
            else:
                # Subtitle tetap; riwayat tebakan dikosongkan supaya huruf sistem lama tidak terbawa.
                sistem, penyaring, perangkai.terakhir = baru, Penyaring(), None
                perangkai.teks_kata = teks_kata[sistem]
                pemantau[sistem].riwayat.clear()
                pesan = f"Mode: {sistem.upper()}"
                print(pesan)
            pesan_sampai = sekarang + 2.0
        elif tombol == ord("h"):
            contekan = not contekan
        elif tombol == ord("k"):
            if kamera_nyala:
                cap.release()  # webcam benar-benar dilepas (lampu kamera mati)
                layar_mati = np.zeros_like(frame)
                kamera_nyala = False
                pesan = "Kamera dimatikan"
            else:
                try:
                    cap = buka_kamera(args.kamera)
                    kamera_nyala = True
                    pesan = "Kamera menyala"
                except RuntimeError:
                    pesan = "Kamera tidak bisa dibuka. Tutup aplikasi lain yang memakai kamera."
            # Riwayat tebakan dikosongkan supaya huruf sebelum kamera mati tidak terbawa; subtitle tetap.
            penyaring, perangkai.terakhir = Penyaring(), None
            pemantau[sistem].riwayat.clear()
            pesan_sampai = sekarang + 2.0
        elif tombol == ord("d"):
            # Kamera tetap menyala; hanya pembacaan tangan (MediaPipe + model) yang berhenti / jalan lagi.
            deteksi_nyala = not deteksi_nyala
            pesan = "Deteksi tangan menyala" if deteksi_nyala else "Deteksi tangan dimatikan"
            # Riwayat tebakan dikosongkan supaya huruf sebelum deteksi mati tidak terbawa; subtitle tetap.
            penyaring, perangkai.terakhir = Penyaring(), None
            pemantau[sistem].riwayat.clear()
            pesan_sampai = sekarang + 2.0
        elif tombol == ord("f"):
            layar_penuh = not layar_penuh
            cv2.setWindowProperty(JUDUL, cv2.WND_PROP_FULLSCREEN,
                                  cv2.WINDOW_FULLSCREEN if layar_penuh else cv2.WINDOW_NORMAL)

    cap.release()
    cv2.destroyAllWindows()
    if perangkai.teks:
        print(f"Subtitle terakhir: {perangkai.teks}")
    return {"subtitle": perangkai.teks}


def main():
    p = argparse.ArgumentParser(description="Aplikasi Isyara: pengenal isyarat.")
    p.add_argument("--sistem", default="sibi", help="sistem saat mulai: sibi atau bisindo")
    p.add_argument("--kamera", type=int, default=config.KAMERA_DEFAULT)
    p.add_argument("--tanpa-suara", action="store_true")
    p.add_argument("--layar-penuh", action="store_true", help="mulai dalam layar penuh")
    p.add_argument("--hasil", help="(dipakai launcher) file JSON untuk hasil akhir")
    args = p.parse_args()
    proses.jalankan_aman(lambda: jalankan(args), args.hasil)


if __name__ == "__main__":
    main()
