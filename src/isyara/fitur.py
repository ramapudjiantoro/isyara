"""Mengubah 21 landmark tangan MediaPipe menjadi vektor fitur.

Tujuannya: yang tersisa hanya BENTUK tangan (dan arah kasarnya), tidak tergantung pada
- posisi tangan di layar dan jaraknya ke kamera (normalisasi: geser + skala),
- bentuk layar kamera 16:9 atau 4:3 (koreksi rasio: x dan y dibuat satuan yang sama),
- tangan yang sedikit miring atau berputar (semua ukuran dihitung relatif terhadap telapak).

Versi 3 (07-12-2026): uji "tangan dimiringkan +-20 derajat" pada data asli SIBI naik dari 84,1%
(versi 2, yang memakai 63 koordinat mentah) menjadi 99,4%; U/V/R, B/HAPUS, I/Y tidak lagi
tertukar karena kemiringan. Detail di docs/04-eksperimen.md.
"""
import numpy as np

from isyara import config

JUMLAH_TITIK = 21
PERGELANGAN = 0
PANGKAL_JARI_TENGAH = 9
UJUNG_JARI = (4, 8, 12, 16, 20)  # jempol, telunjuk, tengah, manis, kelingking
PANGKAL_TELUNJUK, UJUNG_TELUNJUK, UJUNG_TENGAH, PANGKAL_KELINGKING = 5, 8, 12, 17
# Ruas setiap jari dari pergelangan ke ujung: jempol, telunjuk, tengah, manis, kelingking.
RUAS_JARI = ((0, 1, 2, 3, 4), (0, 5, 6, 7, 8), (0, 9, 10, 11, 12), (0, 13, 14, 15, 16), (0, 17, 18, 19, 20))
# Pasangan tulang untuk sudut renggang: jempol-telunjuk, telunjuk-tengah, tengah-manis, manis-kelingking,
# dan telunjuk-tengah dari pangkal ke UJUNG (paling membedakan U yang rapat dan V yang renggang).
RENGGANG = (((1, 2), (5, 6)), ((5, 6), (9, 10)), ((9, 10), (13, 14)), ((13, 14), (17, 18)), ((5, 8), (9, 12)))
JUMLAH_FITUR = 15 + 5 + 10 + 1 + 6  # 37 angka (VERSI_FITUR 3)


def normalisasi(titik: np.ndarray, rasio: float | None = None) -> np.ndarray:
    """titik: array (21, 3) berisi x, y, z dari MediaPipe.

    0. (Kalau rasio diberikan) y dikali tinggi/lebar frame, supaya x dan y bersatuan sama.
       MediaPipe memberi x per LEBAR frame dan y per TINGGI frame, jadi tanpa koreksi ini
       tangan yang sama tampak lebih "gepeng" di kamera 16:9 daripada di kamera 4:3.
    1. Geser semua titik sehingga pergelangan menjadi (0, 0, 0).
    2. Skala dengan jarak pergelangan ke pangkal jari tengah (ukuran telapak).
    Hasil: array datar berukuran 63.
    """
    titik = np.array(titik, dtype=np.float32)
    if titik.shape != (JUMLAH_TITIK, 3):
        raise ValueError(f"Butuh bentuk (21, 3), dapat {titik.shape}")
    if rasio is not None:
        titik[:, 1] *= rasio
    relatif = titik - titik[PERGELANGAN]
    ukuran = np.linalg.norm(relatif[PANGKAL_JARI_TENGAH])
    if ukuran < 1e-6:
        raise ValueError("Ukuran telapak nol; landmark tidak valid")
    return (relatif / ukuran).flatten()


def _satuan(v: np.ndarray) -> np.ndarray:
    return v / (np.linalg.norm(v) + 1e-9)


def _sudut(a: np.ndarray, b: np.ndarray) -> float:
    """Sudut (radian) antara dua arah: 0 = searah, pi = berlawanan."""
    return float(np.arccos(np.clip(_satuan(a) @ _satuan(b), -1.0, 1.0)))


def bingkai_telapak(n: np.ndarray) -> np.ndarray:
    """Tiga sumbu yang "menempel" di telapak: ke jari tengah, ke samping, dan keluar dari telapak.

    Koordinat yang diukur dengan sumbu ini tidak berubah saat seluruh tangan dimiringkan atau diputar.
    """
    ke_jari = _satuan(n[PANGKAL_JARI_TENGAH])
    keluar = _satuan(np.cross(n[PANGKAL_TELUNJUK], n[PANGKAL_KELINGKING]))
    samping = _satuan(np.cross(ke_jari, keluar))
    keluar = np.cross(samping, ke_jari)
    return np.stack([samping, ke_jari, keluar])


def fitur_lengkap(titik: np.ndarray, rasio: float | None = None, cermin: bool = False) -> np.ndarray:
    """Satu tangan -> 37 angka (VERSI_FITUR 3).

    - 15 sudut tekuk: setiap jari punya 3 sendi; lurus = 0, menekuk = besar (mis. A/S/E vs B).
    - 5 sudut renggang antar-jari (U yang rapat vs V yang renggang, B vs HAPUS).
    - 10 jarak antar-ujung jari, dibagi ukuran telapak (jari bersentuhan atau tidak, mis. O, F).
    - 1 tanda silang telunjuk-tengah (R): negatif kalau keduanya bertukar posisi dibanding pangkalnya,
      diukur di bingkai telapak sehingga tetap terbaca walau tangan miring.
    - 6 arah tangan terhadap kamera (arah jari dan arah telapak), supaya isyarat yang bentuknya sama
      tapi arahnya beda tetap terbedakan (SIBI H vs U, K vs P, G vs Q).
    cermin=True untuk tangan KIRI: dicerminkan dulu supaya pemakai kidal dikenali seperti tangan kanan.
    """
    n = normalisasi(titik, rasio).reshape(JUMLAH_TITIK, 3).astype(np.float64)
    if cermin:
        n[:, 0] = -n[:, 0]
    sumbu = bingkai_telapak(n)
    q = n @ sumbu.T  # koordinat di bingkai telapak
    tekuk = [_sudut(n[r[i + 1]] - n[r[i]], n[r[i + 2]] - n[r[i + 1]]) for r in RUAS_JARI for i in range(3)]
    renggang = [_sudut(n[a2] - n[a1], n[b2] - n[b1]) for (a1, a2), (b1, b2) in RENGGANG]
    jarak = [np.linalg.norm(q[a] - q[b]) for i, a in enumerate(UJUNG_JARI) for b in UJUNG_JARI[i + 1:]]
    silang = (q[UJUNG_TELUNJUK, 0] - q[UJUNG_TENGAH, 0]) * np.sign(q[PANGKAL_TELUNJUK, 0] - q[PANGKAL_JARI_TENGAH, 0])
    arah = np.concatenate([sumbu[1], sumbu[2]])  # arah jari & arah keluar telapak, di koordinat kamera
    return np.concatenate([tekuk, renggang, jarak, [silang], arah]).astype(np.float32)


JUMLAH_FITUR_DUA = 2 * JUMLAH_FITUR + 3 + 25 + 1  # 103 (VERSI_DUA_TANGAN 2)


def urutkan_tangan(daftar_tangan: list) -> list:
    """Urutkan tangan dari KIRI ke KANAN layar (posisi pergelangan), maksimal 2.

    Label Left/Right dari MediaPipe kadang tertukar saat dua tangan saling menempel,
    sedangkan posisi kiri-kanan di layar jauh lebih stabil.
    """
    daftar = [np.asarray(t, dtype=np.float32) for t in daftar_tangan][:2]
    return sorted(daftar, key=lambda t: t[PERGELANGAN, 0])


def fitur_dua_tangan(daftar_tangan: list, rasio: float | None = None) -> np.ndarray:
    """1 atau 2 tangan -> 103 angka (dipakai BISINDO, yang banyak hurufnya dua tangan).

    - 37 + 37: fitur_lengkap tangan kiri-layar dan kanan-layar (kosong = 0 kalau cuma 1 tangan).
    - 3: posisi pergelangan kanan dilihat dari pergelangan kiri, dibagi ukuran telapak.
    - 25: jarak setiap ujung jari kiri ke setiap ujung jari kanan (menempel atau tidak).
    - 1: jumlah tangan (1 atau 2).
    Tangan tidak dicerminkan: di BISINDO posisi tangan kiri/kanan ikut menentukan arti.
    """
    daftar = urutkan_tangan(daftar_tangan)
    if not daftar:
        raise ValueError("Butuh minimal 1 tangan")
    if rasio is not None:
        daftar = [t * np.array([1.0, rasio, 1.0], dtype=np.float32) for t in daftar]
    kosong = np.zeros(JUMLAH_FITUR, dtype=np.float32)
    bentuk = [fitur_lengkap(t) for t in daftar] + [kosong] * (2 - len(daftar))  # rasio sudah dikoreksi
    hubungan = np.zeros(3 + 25, dtype=np.float32)
    if len(daftar) == 2:
        kiri, kanan = daftar
        ukuran = (np.linalg.norm(kiri[PANGKAL_JARI_TENGAH] - kiri[PERGELANGAN])
                  + np.linalg.norm(kanan[PANGKAL_JARI_TENGAH] - kanan[PERGELANGAN])) / 2
        if ukuran < 1e-6:
            raise ValueError("Ukuran telapak nol; landmark tidak valid")
        geser = (kanan[PERGELANGAN] - kiri[PERGELANGAN]) / ukuran
        jarak = [np.linalg.norm(kiri[a] - kanan[b]) / ukuran for a in UJUNG_JARI for b in UJUNG_JARI]
        hubungan = np.concatenate([geser, jarak]).astype(np.float32)
    return np.concatenate([*bentuk, hubungan, [len(daftar)]]).astype(np.float32)


def bentuk_tangan(daftar_tangan: list, rasio: float | None = None) -> list:
    """Bentuk tangan saja (titik ternormalisasi 21 x 3 per tangan, urut kiri-kanan layar).

    Dipakai untuk mengukur apakah tangan sedang DIAM atau masih berganti bentuk (penyaring.PemantauGerak).
    """
    rasio = config.RASIO_DATA_LAMA if rasio is None else rasio
    return [normalisasi(t, rasio).reshape(JUMLAH_TITIK, 3) for t in urutkan_tangan(daftar_tangan)]


def perubahan_bentuk(a: list, b: list) -> float:
    """Rata-rata pergeseran titik antara dua bentuk tangan (satuan: ukuran telapak).

    Tangan terbesar perubahannya yang dipakai. inf kalau jumlah tangannya berbeda (pasti sedang berubah).
    """
    if not a or not b or len(a) != len(b):
        return float("inf")
    return max(float(np.linalg.norm(x - y, axis=1).mean()) for x, y in zip(a, b))


def untuk_sistem(sistem: str, daftar_tangan: list, rasio: float | None = None, sisi: list | None = None) -> np.ndarray:
    """Pintu tunggal fitur: SIBI = 1 tangan (37 angka), BISINDO = 1-2 tangan (103 angka).

    rasio: tinggi/lebar frame kamera (None = rasio kamera saat data lama direkam, config.RASIO_DATA_LAMA).
    sisi : label 'Left'/'Right' per tangan dari MediaPipe; SIBI mencerminkan tangan kiri (pemakai kidal).
    """
    rasio = config.RASIO_DATA_LAMA if rasio is None else rasio
    if sistem == "bisindo":
        return fitur_dua_tangan(daftar_tangan, rasio)
    kiri = bool(sisi) and sisi[0] == "Left"
    return fitur_lengkap(daftar_tangan[0], rasio, cermin=kiri)


def tangan_terbaca(hasil, sistem: str) -> tuple:
    """Hasil MediaPipe satu frame -> (daftar titik, daftar sisi 'Left'/'Right').

    MediaPipe kadang sesaat melaporkan LEBIH banyak tangan daripada max_num_hands (T20).
    SIBI: ambil tangan pertama. BISINDO: frame itu dilewati (daftar kosong), karena tidak
    bisa dipastikan dua tangan mana yang benar.
    """
    titik = [dari_mediapipe(t) for t in hasil.multi_hand_landmarks or []]
    sisi = [h.classification[0].label for h in hasil.multi_handedness or []]
    maks = config.MAKS_TANGAN[sistem]
    if len(titik) > maks and maks > 1:
        return [], []
    return titik[:maks], sisi[:maks]


def dari_mediapipe(hand_landmarks) -> np.ndarray:
    """Ambil (21, 3) dari objek hasil MediaPipe Hands."""
    return np.array([[p.x, p.y, p.z] for p in hand_landmarks.landmark], dtype=np.float32)
