"""Pemandu rekam: membawa perekam huruf demi huruf, beberapa sesi per huruf.

Logika dipisah dari tampilan kamera supaya bisa dites tanpa webcam.
"""
from isyara import config
from isyara.dataset import HURUF

# Variasi tiap sesi supaya data beragam (model jadi tahan berbagai kondisi).
VARIASI = [
    "Sesi normal: jarak +-50 cm, tangan di tengah",
    "Lebih DEKAT: +-30 cm, geser ke kiri-kanan",
    "Lebih JAUH: +-80 cm, tangan agak miring",
    "Cahaya/posisi beda: pindah tempat duduk atau putar sedikit",
]

# Huruf yang aslinya bergerak di SIBI: rekam pose AKHIR-nya saja.
# BISINDO: menurut poster difabel.id, R bertanda gerak dan J tampaknya bergerak. Cocokkan dengan acuan tim.
BERGERAK = {"sibi": {"J", "Z"}, "bisindo": {"J", "R"}}

# Pose perintah (bukan huruf). Bentuk SPASI ditentukan sendiri oleh perekam.
PETUNJUK_PERINTAH = {
    config.LABEL_SPASI: "Pose SPASI buatanmu (harus beda dari semua huruf & HAPUS)",
    config.LABEL_HAPUS: "Lima jari terbuka & renggang, telapak ke kamera (seperti tos)",
}


def urai_huruf(teks: str) -> list:
    """'A-Z' -> A..Z, 'A,B,K' -> [A, B, K], 'M-P,S' -> [M, N, O, P, S], 'SPASI,HAPUS' -> pose perintah."""
    hasil = []
    for bagian in teks.upper().replace(" ", "").split(","):
        if not bagian:
            continue
        if "-" in bagian:
            awal, akhir = bagian.split("-", 1)
            if awal not in HURUF or akhir not in HURUF or awal > akhir:
                raise ValueError(f"Rentang huruf tidak valid: '{bagian}'")
            hasil += HURUF[HURUF.index(awal):HURUF.index(akhir) + 1]
        elif bagian in HURUF or bagian in config.PERINTAH:
            hasil.append(bagian)
        else:
            raise ValueError(f"Bukan huruf A-Z atau {'/'.join(config.PERINTAH)}: '{bagian}'")
    if not hasil:
        raise ValueError("Daftar huruf kosong")
    return list(dict.fromkeys(hasil))  # buang duplikat, urutan tetap


class Pemandu:
    def __init__(self, daftar: list, sesi_per_huruf: int = 3):
        if sesi_per_huruf < 1:
            raise ValueError("sesi_per_huruf minimal 1")
        self.daftar = daftar
        self.sesi_per_huruf = sesi_per_huruf
        self.indeks = 0
        self.sesi = {h: 0 for h in daftar}  # sesi yang selesai di run ini

    @property
    def huruf(self) -> str:
        return self.daftar[self.indeks]

    @property
    def sesi_sekarang(self) -> int:
        return self.sesi[self.huruf]

    @property
    def petunjuk_variasi(self) -> str:
        return VARIASI[min(self.sesi_sekarang, len(VARIASI) - 1)]

    @property
    def semua_selesai(self) -> bool:
        return all(n >= self.sesi_per_huruf for n in self.sesi.values())

    def selesai_satu_sesi(self) -> bool:
        """Catat satu sesi selesai. Kembalikan True kalau pindah ke huruf berikutnya."""
        self.sesi[self.huruf] += 1
        if self.sesi[self.huruf] >= self.sesi_per_huruf:
            return self.lanjut()
        return False

    def lanjut(self) -> bool:
        if self.indeks < len(self.daftar) - 1:
            self.indeks += 1
            return True
        return False

    def mundur(self) -> bool:
        if self.indeks > 0:
            self.indeks -= 1
            return True
        return False
