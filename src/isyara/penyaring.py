"""Penyaring tebakan dan perangkai subtitle.

Model menebak ±30 kali per detik. Saat tangan berganti bentuk, tebakannya bisa melompat-lompat.
- Penyaring: huruf baru dianggap "stabil" kalau menang suara MAYORITAS dari 10 frame terakhir,
  dan hanya tebakan dengan keyakinan >= 70% yang ikut dihitung.
- Perangkai: huruf stabil ditambahkan ke subtitle SEKALI. Huruf yang sama baru bisa ditambahkan
  lagi (mis. "LL") setelah ada JEDA minimal 5 frame tanpa huruf stabil (tangan turun sebentar).
  Satu-dua frame ragu di tengah tidak dihitung jeda, supaya huruf tidak tergandakan sendiri.
- Pose perintah (config.PERINTAH) mengikuti aturan yang sama, tapi tidak ditulis sebagai teks:
  SPASI = tambah spasi + kembalikan SELURUH kalimat sejauh ini (dibaca ulang utuh: "halo namaku"),
  HAPUS = hapus huruf terakhir. Kalau pose HAPUS DITAHAN, huruf terus terhapus seperti menahan
  tombol backspace: hapus 1 langsung, tunggu HAPUS_ULANG_TUNDA detik, lalu 1 lagi setiap
  HAPUS_ULANG_JEDA detik sampai tangan berganti pose atau turun.
- Isyarat KATA (buatan pengguna, ID K001 dst., lihat isyara.kosakata) ditulis utuh beserta spasi,
  dan langsung diucapkan. HAPUS setelah kata menghapus kata itu utuh, bukan satu huruf.
"""
import time
from collections import Counter, deque
from typing import NamedTuple

from isyara import config, fitur


class PemantauGerak:
    """Apakah tangan sedang DIAM (pose sudah jadi) atau masih berganti bentuk? (T37, 08-12-2026)

    Bentuk tangan sekarang dibanding bentuk GERAK_JEDA_FRAME frame sebelumnya. Kalau berubah lebih dari
    `batas` (dihitung dari rekaman, model.kalibrasi), tangan dianggap masih bergerak, dan tebakannya
    tidak ikut dihitung penyaring. Hasilnya: huruf tidak keluar duluan saat tangan sedang menuju pose,
    dan peralihan dari satu huruf ke huruf lain tidak memunculkan huruf-huruf nyasar.
    Setelah tangan muncul, perlu GERAK_JEDA_FRAME frame dulu sebelum bisa dinilai diam.
    batas=None (model lama tanpa kalibrasi) = selalu dianggap diam, perilaku seperti sebelumnya.
    """

    def __init__(self, batas: float | None, jeda: int = config.GERAK_JEDA_FRAME):
        self.batas = batas
        self.jeda = jeda
        self.riwayat = deque(maxlen=jeda + 1)

    def tambah(self, bentuk: list) -> bool:
        """bentuk = fitur.bentuk_tangan(...) frame ini, atau [] kalau tidak ada tangan. True = diam."""
        if not bentuk:
            self.riwayat.clear()
            return False
        self.riwayat.append(bentuk)
        if self.batas is None:
            return True
        if len(self.riwayat) <= self.jeda:
            return False
        return fitur.perubahan_bentuk(self.riwayat[0], bentuk) <= self.batas


class Penyaring:
    def __init__(self, jendela: int = config.JENDELA_SMOOTHING, ambang: float = config.AMBANG_CONFIDENCE):
        self.jendela = jendela
        self.ambang = ambang
        self.riwayat = deque(maxlen=jendela)

    def tambah(self, label, keyakinan: float = 0.0):
        """Masukkan tebakan 1 frame (label=None kalau tidak ada tangan). Kembalikan huruf stabil atau None."""
        self.riwayat.append(label if label is not None and keyakinan >= self.ambang else None)
        if len(self.riwayat) < self.jendela:
            return None
        suara = Counter(x for x in self.riwayat if x is not None)
        if not suara:
            return None
        huruf, jumlah = suara.most_common(1)[0]
        return huruf if jumlah > self.jendela // 2 else None


class Kejadian(NamedTuple):
    """Apa yang baru terjadi di subtitle. jenis: 'huruf', 'kata', 'spasi', atau 'hapus'."""
    jenis: str
    teks: str  # huruf yang ditambah / kata isyarat / seluruh kalimat saat spasi / potongan yang dihapus


class Perangkai:
    def __init__(self, panjang_maks: int = 200, jeda_min: int = 5, teks_kata: dict | None = None):
        self.potongan = []  # subtitle disimpan per potongan (huruf, spasi, atau kata utuh) supaya HAPUS tepat
        self.terakhir = None  # label stabil terakhir yang sudah diproses
        self.kosong = 0  # berapa frame berturut-turut tanpa label stabil
        self.panjang_maks = panjang_maks
        self.jeda_min = jeda_min
        self.teks_kata = teks_kata if teks_kata is not None else {}  # {ID kata: teks}, mis. {"K001": "HALO"}
        self.hapus_berikut = 0.0  # kapan hapus berikutnya terjadi kalau pose HAPUS terus ditahan

    @property
    def teks(self) -> str:
        return "".join(self.potongan)

    def _tambah(self, potongan: str):
        self.potongan.append(potongan)
        while len(self.teks) > self.panjang_maks and len(self.potongan) > 1:
            self.potongan.pop(0)

    def tambah(self, stabil, waktu: float | None = None):
        """Proses label stabil 1 frame. Kembalikan Kejadian (untuk suara), atau None kalau tidak ada perubahan.

        waktu: detik saat frame ini (default jam sekarang); dipakai untuk HAPUS yang ditahan.
        """
        waktu = time.monotonic() if waktu is None else waktu
        if stabil is None:
            self.kosong += 1
            if self.kosong >= self.jeda_min:
                self.terakhir = None  # jeda cukup: label yang sama boleh diproses lagi
            return None
        self.kosong = 0
        if stabil == self.terakhir:
            if stabil == config.LABEL_HAPUS and waktu >= self.hapus_berikut:
                # Pose HAPUS DITAHAN: seperti menahan tombol backspace, hapus berulang.
                self.hapus_berikut = waktu + config.HAPUS_ULANG_JEDA
                return self.hapus()
            return None
        self.terakhir = stabil
        if stabil == config.LABEL_SPASI:
            return self.spasi()
        if stabil == config.LABEL_HAPUS:
            # Hapus 1 langsung. Kalau pose masih ditahan HAPUS_ULANG_TUNDA detik, mulai hapus berulang.
            self.hapus_berikut = waktu + config.HAPUS_ULANG_TUNDA
            return self.hapus()
        if stabil in self.teks_kata:
            return self.kata(self.teks_kata[stabil])
        self._tambah(stabil)
        return Kejadian("huruf", stabil)

    def kata(self, kata: str):
        """Isyarat kata: tulis kata utuh + spasi (dipisah dari ejaan sebelumnya). Kembalikan Kejadian('kata')."""
        if self.teks and not self.teks.endswith(" "):
            self._tambah(" ")
        self._tambah(kata + " ")
        return Kejadian("kata", kata)

    def spasi(self):
        """Tutup kata terakhir dengan spasi. Kembalikan Kejadian('spasi', kalimat), atau None kalau tidak ada kata.

        kalimat = SELURUH subtitle sejauh ini (bukan hanya kata terakhir), supaya dibaca ulang utuh:
        H-A-L-O SPASI -> "HALO", lalu N-A-M-A-K-U SPASI -> "HALO NAMAKU".
        """
        if not self.teks or self.teks.endswith(" "):
            return None
        self._tambah(" ")
        return Kejadian("spasi", " ".join(self.teks.split()))

    def hapus(self):
        """Hapus potongan terakhir: 1 huruf, 1 spasi, atau 1 kata isyarat utuh. None kalau subtitle kosong."""
        if not self.potongan:
            return None
        return Kejadian("hapus", self.potongan.pop())

    def bersihkan(self):
        self.potongan, self.terakhir, self.kosong, self.hapus_berikut = [], None, 0, 0.0
