"""Tombol yang bisa diklik mouse di jendela kamera OpenCV.

Jendela OpenCV tidak punya tombol bawaan. Di sini tombol digambar di atas frame, lalu klik mouse
dicocokkan dengan posisi kotaknya. Analogi web: seperti <button> yang digambar di <canvas>,
dengan event listener 'click' yang mengecek koordinat.

Pengguna tetap bisa memakai tombol keyboard lama (q, m, SPASI, ...); klik hanya menambah cara.
"""
import cv2

FONT = cv2.FONT_HERSHEY_SIMPLEX
WARNA_TOMBOL = (60, 60, 60)
WARNA_SOROT = (0, 150, 255)
WARNA_PENTING = (0, 0, 190)
PUTIH = (255, 255, 255)


class PapanTombol:
    def __init__(self, jendela: str):
        self.jendela = jendela
        self.kotak = []  # [(kode, x1, y1, x2, y2)] posisi tombol di frame terakhir
        self.antrian = []  # kode tombol yang diklik, belum diproses
        self.mouse = (-1, -1)
        cv2.setMouseCallback(jendela, self._mouse)

    def _mouse(self, event, x, y, flags, param):
        # OpenCV sudah mengubah posisi mouse ke koordinat frame, juga saat jendela diperbesar/layar penuh.
        self.mouse = (x, y)
        if event == cv2.EVENT_LBUTTONUP:
            for kode, x1, y1, x2, y2 in self.kotak:
                if x1 <= x <= x2 and y1 <= y <= y2:
                    self.antrian.append(kode)
                    break

    def atur(self, kotak):
        """Pakai posisi tombol yang digambar modul lain (isyara.tampilan): [(kode, x1, y1, x2, y2)]."""
        self.kotak = list(kotak)

    def ambil(self):
        """Kode tombol yang diklik sejak frame lalu (satu per panggilan), atau None."""
        return self.antrian.pop(0) if self.antrian else None

    def gambar(self, frame, daftar, y_bawah: int, skala: float | None = None):
        """Gambar satu baris tombol di tengah, bagian bawahnya di y_bawah.

        daftar: [(kode, teks)] atau [(kode, teks, penting)]; penting=True diberi warna merah.
        """
        lebar_frame = frame.shape[1]
        skala = skala or max(0.45, min(0.7, lebar_frame / 1100))
        jarak, pad = 8, 12
        ukuran = [cv2.getTextSize(t[1], FONT, skala, 1)[0] for t in daftar]
        total = sum(w + 2 * pad for w, _ in ukuran) + jarak * (len(daftar) - 1)
        if total > lebar_frame - 10:  # terlalu lebar: perkecil huruf lalu hitung ulang
            return self.gambar(frame, daftar, y_bawah, skala * (lebar_frame - 10) / total)
        tinggi = int(max(h for _, h in ukuran) + 2 * pad)
        x = (lebar_frame - total) // 2
        y1 = y_bawah - tinggi
        self.kotak = []
        lapisan = frame.copy()
        for item, (w, h) in zip(daftar, ukuran):
            kode, teks = item[0], item[1]
            penting = len(item) > 2 and item[2]
            x2 = x + w + 2 * pad
            disorot = x <= self.mouse[0] <= x2 and y1 <= self.mouse[1] <= y_bawah
            warna = WARNA_SOROT if disorot else (WARNA_PENTING if penting else WARNA_TOMBOL)
            cv2.rectangle(lapisan, (x, y1), (x2, y_bawah), warna, -1)
            self.kotak.append((kode, x, y1, x2, y_bawah))
            x = x2 + jarak
        cv2.addWeighted(lapisan, 0.85, frame, 0.15, 0, frame)
        for (kode, x1, _, x2, _), item, (w, h) in zip(self.kotak, daftar, ukuran):
            cv2.rectangle(frame, (x1, y1), (x2, y_bawah), PUTIH, 1)
            cv2.putText(frame, item[1], (x1 + pad, y_bawah - pad), FONT, skala, PUTIH, 1, cv2.LINE_AA)
        return tinggi


def jendela_ditutup(jendela: str) -> bool:
    """True kalau pengguna menutup jendela dengan tombol X di pojok."""
    try:
        return cv2.getWindowProperty(jendela, cv2.WND_PROP_VISIBLE) < 1
    except cv2.error:
        return True


def skala_muat(teks: str, lebar_maks: int, skala_awal: float, tebal: int = 2) -> float:
    """Perkecil skala huruf sampai teks muat di lebar_maks piksel."""
    skala = skala_awal
    while skala > 0.4 and cv2.getTextSize(teks, FONT, skala, tebal)[0][0] > lebar_maks:
        skala -= 0.1
    return skala
