"""Tampilan jendela kamera Isyara (desain 08-12-2026).

Analogi web: jalankan.py = "controller", modul ini = "view/CSS". Tugasnya hanya MENGGAMBAR:
- Video tampil UTUH. Di atasnya hanya chip kecil transparan di pojok (mode, huruf terbaca, fps).
- Subtitle dan baris tombol ada di panel bawah, DI LUAR video, jadi tidak menutupi tangan.
- Contekan (tombol h) membuka panel di kanan video yang berisi gambar abjad mode aktif.
Teks digambar dengan Pillow memakai font Plus Jakarta Sans (aset/fonts, lisensi OFL), karena font
bawaan OpenCV (Hershey) kaku dan tidak bisa diganti. Panel hanya digambar ulang saat isinya
berubah (cache), supaya fps tidak turun.
"""
import os
from functools import lru_cache
from pathlib import Path
from typing import NamedTuple

import cv2
import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

from isyara import config

ASET = config.ROOT / "aset"
FONT_UTAMA = ASET / "fonts" / "PlusJakartaSans[wght].ttf"
FONT_CADANGAN = {"Regular": "segoeui.ttf", "Medium": "segoeui.ttf", "SemiBold": "seguisb.ttf",
                 "Bold": "segoeuib.ttf", "ExtraBold": "segoeuib.ttf"}
LEBAR_TAMPIL = 1280  # video kecil (mis. 640x360) diperbesar ke lebar ini, supaya teks tetap tajam
LEBAR_SUBTITLE_MIN = 360  # lebar minimal (pada 1280) yang disisakan untuk subtitle di tengah panel bawah

# Warna (RGB). Gelap, kontras tinggi, satu warna aksen.
LATAR = (13, 17, 23)
PANEL = (22, 27, 34)
GARIS = (48, 54, 61)
TEKS = (240, 246, 252)
REDUP = (139, 148, 158)
AKSEN = (45, 212, 191)
AKSEN_GELAP = (17, 78, 74)
BAHAYA = (248, 113, 113)
KUNING = (250, 204, 21)


class Tombol(NamedTuple):
    kode: str   # kode yang dikirim saat diklik (sama dengan tombol keyboard, lihat jalankan.py)
    teks: str   # label kecil di bawah ikon
    kunci: str  # petunjuk tombol keyboard, mis. "M"
    jenis: str = "biasa"  # biasa | aktif | bahaya
    ikon: str = ""  # nama di IKON


# Ikon tombol = huruf dari font ikon bawaan Windows (Segoe Fluent Icons di Windows 11, Segoe MDL2 Assets
# di Windows 10; kode hurufnya sama). Tanpa unduhan dan tanpa library tambahan.
IKON = {"ganti": "", "spasi": "", "hapus": "", "bersihkan": "", "suara": "",
        "bisu": "", "contekan": "", "layar": "", "keluar": "",
        "kamera": chr(0xE714), "kamera_mati": chr(0xE714)}
# Ikon yang DIGAMBAR sendiri (tidak ada di font ikon Windows): telapak tangan terbuka untuk tombol Deteksi.
IKON_GAMBAR = {"deteksi", "deteksi_mati"}
# Ikon yang diberi garis coret (font ikon Windows tidak punya "kamera mati" yang pasti sama di Windows 10
# dan 11, jadi dibuat sendiri dari ikon kamera; "deteksi mati" = telapak tangan dicoret).
IKON_CORET = {"kamera_mati", "deteksi_mati"}
FONT_IKON = ("SegoeIcons.ttf", "segmdl2.ttf")


class Keadaan(NamedTuple):
    """Semua yang perlu ditampilkan pada satu frame."""
    sistem: str
    subtitle: str
    tombol: tuple
    label: str | None = None  # teks isyarat yang sedang terbaca (None = tidak ada tangan)
    yakin: float = 0.0
    fps: float = 0.0
    pesan: str = ""
    contekan: bool = False
    status: str = ""  # "" = dihitung, "gerak" = tangan belum diam (tebakan belum dihitung, T37)
    kamera: bool = True  # False = kamera dimatikan pengguna (tombol k)
    deteksi: bool = True  # False = deteksi tangan dimatikan (tombol d); kamera tetap menyala


@lru_cache(maxsize=64)
def font(ukuran: float, berat: str = "Regular"):
    """Font Plus Jakarta Sans; kalau berkasnya hilang, Segoe UI bawaan Windows."""
    ukuran = max(8, int(round(ukuran)))
    if FONT_UTAMA.is_file():
        try:
            f = ImageFont.truetype(str(FONT_UTAMA), ukuran)
            f.set_variation_by_name(berat)
            return f
        except (OSError, ValueError):
            pass
    windows = Path(os.environ.get("WINDIR", r"C:\Windows")) / "Fonts"
    try:
        return ImageFont.truetype(str(windows / FONT_CADANGAN.get(berat, "segoeui.ttf")), ukuran)
    except OSError:
        return ImageFont.load_default(ukuran)


@lru_cache(maxsize=8)
def font_ikon(ukuran: float):
    """Font ikon Windows, atau None kalau tidak ada (tombol lalu hanya berisi tulisan)."""
    windows = Path(os.environ.get("WINDIR", r"C:\Windows")) / "Fonts"
    for nama in FONT_IKON:
        try:
            return ImageFont.truetype(str(windows / nama), max(8, int(round(ukuran))))
        except OSError:
            continue
    return None


@lru_cache(maxsize=16)
def ikon_telapak(ukuran: int, warna: tuple) -> Image.Image:
    """Ikon telapak tangan terbuka (garis luar saja, gaya sama dengan ikon lain), ukuran x ukuran piksel.

    Digambar sekali dalam ukuran 8x lalu diperkecil supaya halus; hasilnya disimpan (cache), jadi tidak
    membebani fps. Satuan di bawah = kotak 24x24 seperti ikon SVG di website.
    """
    k = 8
    besar = 24 * k
    isi = Image.new("L", (besar, besar), 0)
    d = ImageDraw.Draw(isi)
    u = lambda v: v * k  # noqa: E731  (satuan 24 -> piksel besar)
    # Telapak
    d.rounded_rectangle((u(6.2), u(10.5), u(19.2), u(22.5)), radius=u(4.5), fill=255)
    # Empat jari tegak, sedikit renggang (telunjuk, tengah, manis, kelingking)
    for x, atas in ((6.2, 4.6), (9.5, 2.0), (12.8, 3.0), (16.1, 6.0)):
        d.rounded_rectangle((u(x), u(atas), u(x + 3.1), u(14)), radius=u(1.55), fill=255)
    # Ibu jari: miring ke kiri bawah
    d.line((u(7.5), u(16.5), u(3.2), u(11.2)), fill=255, width=round(u(3.1)))
    for x, y in ((7.5, 16.5), (3.2, 11.2)):
        d.ellipse((u(x - 1.55), u(y - 1.55), u(x + 1.55), u(y + 1.55)), fill=255)
    # Garis luar = bentuk penuh dikurangi bentuk yang dikikis selebar garis
    dalam = isi.filter(ImageFilter.MinFilter(15))
    garis = ImageChops.subtract(isi, dalam).resize((ukuran, ukuran), Image.LANCZOS)
    hasil = Image.new("RGBA", (ukuran, ukuran), warna + (0,))
    hasil.putalpha(garis)
    return hasil


def path_contekan(sistem: str) -> Path:
    return ASET / "contekan" / f"{sistem}.png"


@lru_cache(maxsize=4)
def _gambar_contekan(sistem: str, ubah: float):
    """Gambar contekan (RGB) atau None. `ubah` = waktu berkas, supaya gambar baru langsung terbaca."""
    path = path_contekan(sistem)
    if not path.is_file():
        return None
    with Image.open(path) as g:
        return g.convert("RGB")


def gambar_contekan(sistem: str):
    path = path_contekan(sistem)
    return _gambar_contekan(sistem, path.stat().st_mtime if path.is_file() else 0.0)


@lru_cache(maxsize=256)
def _chip(bagian: tuple, s: float):
    """Chip kecil transparan: bagian = ((teks, warna, berat, ukuran), ...). Hasil (rgb, alpha) numpy."""
    pad_x, pad_y, jarak = 14 * s, 8 * s, 8 * s
    huruf = [(t, w, font(u * s, b)) for t, w, b, u in bagian]
    lebar = [f.getlength(t) for t, _, f in huruf]
    tinggi = max(f.getbbox("Ag")[3] for _, _, f in huruf)
    L = int(sum(lebar) + jarak * (len(huruf) - 1) + 2 * pad_x)
    T = max(int(tinggi + 2 * pad_y), int(44 * s))  # semua chip sama tinggi, supaya sejajar
    gambar = Image.new("RGBA", (L, T), (0, 0, 0, 0))
    d = ImageDraw.Draw(gambar)
    d.rounded_rectangle((0, 0, L - 1, T - 1), radius=T // 2, fill=(13, 17, 23, 175))
    x = pad_x
    for (t, w, f), lb in zip(huruf, lebar):
        d.text((x, T / 2), t, font=f, fill=w + (255,), anchor="lm")
        x += lb + jarak
    a = np.asarray(gambar)
    alpha = np.ascontiguousarray(a[:, :, 3], dtype=np.float32) / 255
    return np.ascontiguousarray(a[:, :, 2::-1]), alpha, 1 - alpha  # BGR, bobot chip, bobot video


def tempel_chip(video, chip, x: int, y: int):
    """Campur chip ke video di posisi (x, y), aman kalau sebagian keluar dari frame."""
    bgr, alpha, sisa = chip
    T, L = video.shape[:2]
    h, w = bgr.shape[:2]
    x, y = max(0, x), max(0, y)
    w, h = min(w, L - x), min(h, T - y)
    if w <= 0 or h <= 0:
        return
    area = video[y:y + h, x:x + w]
    area[:] = cv2.blendLinear(np.ascontiguousarray(bgr[:h, :w]), np.ascontiguousarray(area),
                              np.ascontiguousarray(alpha[:h, :w]), np.ascontiguousarray(sisa[:h, :w]))


class Tampilan:
    """Menyusun kanvas jendela: [video + panel bawah] (+ panel contekan di kanan)."""

    def __init__(self):
        self._bawah = None  # kunci cache panel bawah yang sedang ada di kanvas
        self._samping = None
        self._kanvas = None  # dipakai ulang setiap frame (tidak membuat array baru)
        self._video = None
        self._tata = (None, None)  # (kunci, hasil _susun_tombol)
        self.kotak = []  # [(kode, x1, y1, x2, y2)] di koordinat kanvas
        self.area_video = (0, 0, 0, 0)

    # ---------- ukuran ----------
    @staticmethod
    def skala(lebar: int) -> float:
        return lebar / 1280

    @staticmethod
    def tinggi_bawah(lebar: int) -> int:
        # Satu baris ringkas (08-12-2026, permintaan Rama: video lebih besar): dulu 200, sekarang 64 (pada lebar 1280).
        return int(round(64 * lebar / 1280))

    def _susun_tombol(self, tombol, lebar: int, y0: int):
        """Posisi tombol: kelompok kiri (isi subtitle) dan kanan (pengaturan), subtitle di TENGAH di antaranya.

        Tombol ringkas: IKON yang menonjol, label kecil di bawahnya, huruf keyboard samar di pojok.
        Diperkecil kalau tidak muat, dengan menyisakan minimal LEBAR_SUBTITLE_MIN untuk subtitle.
        """
        s = self.skala(lebar)
        for ukuran in (10, 9.5, 9, 8.5):
            f, fk = font(ukuran * s, "SemiBold"), font(8 * s, "SemiBold")
            pad, jarak, tinggi = 10 * s, 6 * s, 46 * s
            # Lebar = label, minimal 58; dan cukup supaya petunjuk keyboard di pojok (mis. "Space", "Bksp")
            # tidak menabrak ikon di tengah: ikon 22 + petunjuk di kedua sisi.
            lebar_t = [max(f.getlength(t.teks) + 2 * pad, 58 * s, 24 * s + 2 * (fk.getlength(t.kunci) + 7 * s))
                       for t in tombol]
            if sum(lebar_t) + jarak * (len(tombol) + 1) + 48 * s + LEBAR_SUBTITLE_MIN * s <= lebar:
                break
        kanan_mulai = next((i for i, t in enumerate(tombol) if t.kode in ("k", "s")), len(tombol))
        y1 = int(y0 + (self.tinggi_bawah(lebar) - tinggi) / 2)
        kotak = []
        x = 12 * s
        for t, w in zip(tombol[:kanan_mulai], lebar_t[:kanan_mulai]):
            kotak.append((t.kode, int(x), y1, int(x + w), int(y1 + tinggi)))
            x += w + jarak
        x = lebar - 12 * s
        for t, w in reversed(list(zip(tombol[kanan_mulai:], lebar_t[kanan_mulai:]))):
            kotak.insert(kanan_mulai, (t.kode, int(x - w), y1, int(x), int(y1 + tinggi)))
            x -= w + jarak
        return kotak, (f, fk, s)

    # ---------- panel ----------
    def _panel_bawah(self, k: Keadaan, lebar: int, kotak, huruf, sorot: str | None):
        f, fk, s = huruf
        T = self.tinggi_bawah(lebar)
        g = Image.new("RGB", (lebar, T), PANEL)
        d = ImageDraw.Draw(g)
        d.line((0, 0, lebar, 0), fill=GARIS, width=max(1, int(s)))
        # Subtitle di TENGAH layar, di antara kelompok tombol kiri dan kanan (lebar sama ke kiri dan ke kanan).
        # Kalau terlalu panjang, yang tampil bagian akhirnya.
        tengah_x = lebar / 2
        kiri_akhir = max((x2 for _, x1, _, x2, _ in kotak if x2 <= tengah_x), default=0)
        kanan_awal = min((x1 for _, x1, _, x2, _ in kotak if x1 >= tengah_x), default=lebar)
        batas = 2 * min(tengah_x - kiri_akhir, kanan_awal - tengah_x) - 32 * s
        fs = font(34 * s, "Bold")
        lebar_kursor = 10 * s
        teks = k.subtitle
        while teks and fs.getlength(teks) + lebar_kursor > batas:
            teks = teks[1:]
        if teks:
            w = fs.getlength(teks)
            x0 = tengah_x - (w + lebar_kursor) / 2
            d.text((x0, T / 2), teks, font=fs, fill=TEKS, anchor="lm")
            atas, bawah = d.textbbox((x0, T / 2), "A", font=fs, anchor="lm")[1::2]
            d.rectangle((x0 + w + 5 * s, atas, x0 + w + 9 * s, bawah), fill=AKSEN)
        else:
            petunjuk = "Subtitle muncul di sini. Bentuk huruf dan tahan ±½ detik."
            fp = font(15 * s, "Medium")
            if fp.getlength(petunjuk) > batas:
                petunjuk = "Subtitle muncul di sini"
            d.text((tengah_x, T / 2), petunjuk, font=fp, fill=REDUP, anchor="mm")
        # Tombol
        y_atas = self.area_video[3]
        for (kode, x1, y1, x2, y2), t in zip(kotak, k.tombol):
            y1, y2 = y1 - y_atas, y2 - y_atas
            disorot = kode == sorot
            if t.jenis == "aktif":
                isi, garis, warna = AKSEN_GELAP, AKSEN, TEKS
            elif t.jenis == "bahaya":
                isi, garis, warna = (60, 24, 28) if disorot else PANEL, BAHAYA, BAHAYA
            else:
                isi, garis, warna = (40, 46, 54) if disorot else (30, 36, 43), GARIS, TEKS
            if disorot and t.jenis != "bahaya":
                garis = AKSEN
            d.rounded_rectangle((x1, y1, x2, y2), radius=int(11 * s), fill=isi, outline=garis,
                                width=max(1, int(1.5 * s)))
            tengah = (x1 + x2) / 2
            fi = font_ikon(22 * s)
            if fi is not None and (t.ikon in IKON or t.ikon in IKON_GAMBAR):
                if t.ikon in IKON_GAMBAR:
                    uk = int(round(26 * s))
                    ikon = ikon_telapak(uk, warna)
                    g.paste(ikon, (int(tengah - uk / 2), int(y1 + 18 * s - uk / 2)), ikon)
                else:
                    d.text((tengah, y1 + 18 * s), IKON[t.ikon], font=fi, fill=warna, anchor="mm")
                if t.ikon in IKON_CORET:
                    d.line((tengah - 13 * s, y1 + 7 * s, tengah + 13 * s, y1 + 29 * s), fill=warna,
                           width=max(2, int(2.2 * s)))
                d.text((tengah, y2 - 8 * s), t.teks, font=f, fill=warna if t.jenis != "biasa" else REDUP, anchor="mm")
            else:  # font ikon tidak ada (bukan Windows 10/11): tulisan saja
                d.text((tengah, (y1 + y2) / 2), t.teks, font=f, fill=warna, anchor="mm")
            d.text((x2 - 5 * s, y1 + 3 * s), t.kunci, font=fk, fill=(88, 96, 105), anchor="rt")
        return cv2.cvtColor(np.asarray(g), cv2.COLOR_RGB2BGR)

    def _panel_samping(self, sistem: str, lebar: int, tinggi: int, s: float):
        g = Image.new("RGB", (lebar, tinggi), PANEL)
        d = ImageDraw.Draw(g)
        d.line((0, 0, 0, tinggi), fill=GARIS, width=max(1, int(s)))
        pad = 24 * s
        d.text((pad, pad), f"Contekan {sistem.upper()}", font=font(26 * s, "Bold"), fill=TEKS)
        d.text((pad, pad + 38 * s), "Bentuk huruf yang dikenali Isyara", font=font(16 * s, "Medium"), fill=REDUP)
        atas = int(pad + 74 * s)
        contekan = gambar_contekan(sistem)
        if contekan is None:
            d.multiline_text((pad, atas + 20 * s),
                             f"Gambar contekan {sistem.upper()} belum ada.\nSimpan gambarnya sebagai\n"
                             f"aset/contekan/{sistem}.png", font=font(18 * s, "Medium"), fill=KUNING, spacing=8 * s)
        else:
            ruang_l, ruang_t = int(lebar - 2 * pad), int(tinggi - atas - pad - 30 * s)
            skala = min(ruang_l / contekan.width, ruang_t / contekan.height)
            kecil = contekan.resize((max(1, int(contekan.width * skala)), max(1, int(contekan.height * skala))),
                                    Image.LANCZOS)
            kartu = (int(pad), atas, int(pad) + kecil.width, atas + kecil.height)
            d.rounded_rectangle((kartu[0] - 6 * s, kartu[1] - 6 * s, kartu[2] + 6 * s, kartu[3] + 6 * s),
                                radius=int(14 * s), fill=(255, 255, 255))
            g.paste(kecil, (kartu[0], kartu[1]))
        d.text((pad, tinggi - pad), "Tekan H atau klik Contekan untuk menutup", font=font(15 * s, "Medium"),
               fill=REDUP, anchor="ls")
        return cv2.cvtColor(np.asarray(g), cv2.COLOR_RGB2BGR)

    # ---------- utama ----------
    def susun(self, frame, k: Keadaan, mouse=(-1, -1)):
        """frame BGR (sudah ada gambar titik tangan) -> kanvas BGR. Posisi tombol ada di self.kotak."""
        L = max(LEBAR_TAMPIL, frame.shape[1])
        T = int(round(frame.shape[0] * L / frame.shape[1]))
        s = self.skala(L)
        self.area_video = (0, 0, L, T)
        tinggi = T + self.tinggi_bawah(L)
        lebar = L + (int(round(tinggi * 0.62)) if k.contekan else 0)
        if self._kanvas is None or self._kanvas.shape[:2] != (tinggi, lebar):
            self._kanvas = np.zeros((tinggi, lebar, 3), np.uint8)
            self._video = np.zeros((T, L, 3), np.uint8)
            self._bawah = self._samping = None  # kanvas baru: panel wajib digambar ulang
        kanvas = self._kanvas
        if frame.shape[:2] == (T, L):
            self._video[:] = frame
        else:
            cv2.resize(frame, (L, T), dst=self._video, interpolation=cv2.INTER_LINEAR)
        frame = self._video

        # Chip di atas video: kiri atas = mode + huruf terbaca, kanan atas = fps.
        if not k.kamera:
            baca = (("Kamera mati", REDUP, "SemiBold", 17), ("tekan K untuk menyalakan", REDUP, "Medium", 15))
        elif not k.deteksi:
            baca = (("Deteksi tangan mati", REDUP, "SemiBold", 17), ("tekan D untuk menyalakan", REDUP, "Medium", 15))
        elif k.label is None:
            baca = (("Tunjukkan tangan ke kamera", REDUP, "Medium", 17),)
        elif k.status == "gerak":
            baca = ((k.label, REDUP, "Bold", 24), ("tahan diam…", REDUP, "SemiBold", 17))
        else:
            warna = AKSEN if k.yakin >= config.AMBANG_CONFIDENCE else REDUP
            baca = ((k.label, warna, "Bold", 24), (f"{k.yakin:.0%}", REDUP, "SemiBold", 17))
        mode = _chip(((k.sistem.upper(), AKSEN, "ExtraBold", 17),), s)
        tempel_chip(frame, mode, int(20 * s), int(20 * s))
        tempel_chip(frame, _chip(baca, s), int(20 * s + mode[0].shape[1] + 10 * s), int(20 * s))
        fps = _chip(((f"{k.fps:.0f} fps", REDUP, "SemiBold", 15),), s)
        tempel_chip(frame, fps, int(L - 20 * s - fps[0].shape[1]), int(20 * s))
        if k.pesan:
            p = _chip(((k.pesan, KUNING, "SemiBold", 18),), s)
            tempel_chip(frame, p, (L - p[0].shape[1]) // 2, int(T - 20 * s - p[0].shape[0]))

        kanvas[:T, :L] = frame

        # Panel bawah dan samping digambar ulang HANYA kalau isinya berubah; selebihnya tetap di kanvas.
        kunci = (k.tombol, L, T)
        if self._tata[0] != kunci:
            self._tata = (kunci, self._susun_tombol(k.tombol, L, T))
        kotak, huruf = self._tata[1]
        sorot = next((kode for kode, x1, y1, x2, y2 in kotak
                      if x1 <= mouse[0] <= x2 and y1 <= mouse[1] <= y2), None)
        kunci = (L, k.subtitle, k.tombol, sorot)
        if self._bawah != kunci:
            kanvas[T:, :L] = self._panel_bawah(k, L, kotak, huruf, sorot)
            self._bawah = kunci
        self.kotak = kotak

        if k.contekan:
            kunci = (k.sistem, gambar_contekan(k.sistem) is not None)
            if self._samping != kunci:
                kanvas[:, L:] = self._panel_samping(k.sistem, lebar - L, tinggi, s)
                self._samping = kunci
        return kanvas
