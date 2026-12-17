"""Tampilan jendela kamera (src/isyara/tampilan.py): tombol tidak menutupi video, contekan per mode, cepat."""
import json
import os
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
import pytest

from isyara import tampilan
from isyara.tampilan import Keadaan, Tampilan

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from jalankan import daftar_tombol  # noqa: E402

FRAME = np.full((360, 640, 3), 90, np.uint8)  # ukuran webcam laptop Rama


def keadaan(sistem="sibi", contekan=False, subtitle="HALO", label="A", fps=24.0, kamera=True):
    lain = "bisindo" if sistem == "sibi" else "sibi"
    return Keadaan(sistem, subtitle, daftar_tombol(sistem, lain, True, contekan, kamera), label, 0.89, fps, "",
                   contekan, kamera=kamera)


@pytest.mark.parametrize("contekan", [False, True])
@pytest.mark.parametrize("ukuran", [(360, 640), (480, 640), (720, 1280), (1080, 1920)])
def test_tombol_di_luar_video_dan_di_dalam_kanvas(contekan, ukuran):
    t = Tampilan()
    kanvas = t.susun(np.zeros(ukuran + (3,), np.uint8), keadaan(contekan=contekan))
    _, _, lebar_video, tinggi_video = t.area_video
    assert len(t.kotak) == 10
    for kode, x1, y1, x2, y2 in t.kotak:
        assert y1 >= tinggi_video, f"tombol {kode!r} menutupi video"
        assert 0 <= x1 < x2 <= lebar_video and y2 <= kanvas.shape[0], f"tombol {kode!r} keluar kanvas/panel"
    urut = sorted(t.kotak, key=lambda k: k[1])
    for a, b in zip(urut, urut[1:]):
        assert a[3] < b[1], f"tombol {a[0]!r} dan {b[0]!r} bertumpuk"
    if contekan:
        assert kanvas.shape[1] > lebar_video  # panel contekan menambah lebar, tidak menutupi video


def test_video_tampil_utuh():
    frame = np.random.default_rng(0).integers(0, 255, (360, 640, 3), dtype=np.uint8)
    t = Tampilan()
    t.susun(frame, keadaan(label=None))
    kanvas = t.susun(frame, keadaan(label=None))
    # Bagian tengah video (jauh dari chip di pojok) = frame yang diperbesar, tanpa tempelan apa pun.
    import cv2
    besar = cv2.resize(frame, (1280, 720), interpolation=cv2.INTER_LINEAR)
    assert np.array_equal(kanvas[150:600, 100:1180], besar[150:600, 100:1180])


def test_contekan_berganti_sesuai_mode(tmp_path, monkeypatch):
    monkeypatch.setattr(tampilan, "ASET", tmp_path)
    (tmp_path / "contekan").mkdir()
    from PIL import Image
    Image.new("RGB", (200, 200), (255, 0, 0)).save(tmp_path / "contekan" / "sibi.png")
    Image.new("RGB", (200, 200), (0, 0, 255)).save(tmp_path / "contekan" / "bisindo.png")
    t = Tampilan()
    sibi = t.susun(FRAME, keadaan("sibi", True)).copy()
    bisindo = t.susun(FRAME, keadaan("bisindo", True)).copy()
    L = t.area_video[2]
    panel_sibi, panel_bisindo = sibi[:, L:].reshape(-1, 3), bisindo[:, L:].reshape(-1, 3)
    merah, biru = np.array([0, 0, 255]), np.array([255, 0, 0])  # BGR
    assert (panel_sibi == merah).all(1).sum() > 5000 and not (panel_sibi == biru).all(1).any()
    assert (panel_bisindo == biru).all(1).sum() > 5000 and not (panel_bisindo == merah).all(1).any()


def test_contekan_belum_ada_tidak_error(tmp_path, monkeypatch):
    monkeypatch.setattr(tampilan, "ASET", tmp_path)
    kanvas = Tampilan().susun(FRAME, keadaan("bisindo", True))
    assert kanvas.shape[1] > 1280


def test_aset_contekan_sibi_ada():
    assert tampilan.path_contekan("sibi").is_file()


def test_font_plus_jakarta_dipakai():
    assert tampilan.FONT_UTAMA.is_file()
    assert "Plus Jakarta" in " ".join(tampilan.font(20, "Bold").getname())


def ukur_median_ms() -> list:
    """Median waktu menggambar per frame (ms), tanpa dan dengan contekan; subtitle & fps berubah seperti saat dipakai."""
    t = Tampilan()
    hasil = []
    for contekan in (False, True):
        waktu = []
        for i in range(120):
            k = keadaan(contekan=contekan, subtitle="HALO " + "A" * (i // 10), fps=20 + i % 7)
            a = time.perf_counter()
            t.susun(FRAME, k)
            waktu.append(time.perf_counter() - a)
        hasil.append(float(np.median(waktu) * 1000))
    return hasil


def test_cukup_cepat():
    """Median waktu menggambar per frame <= 3 ms.

    Diukur di proses Python BARU: dalam proses pytest yang sama, test lain yang sudah memuat model
    (scikit-learn/MediaPipe) membuat angka ini naik ke ±3,6 ms secara konsisten (08-12-2026), padahal yang mau
    dijaga di sini hanya biaya menggambar tampilan. Batas 3 ms tidak dilonggarkan.
    """
    akar = Path(__file__).resolve().parents[1]
    env = dict(os.environ, PYTHONPATH=os.pathsep.join(str(akar / d) for d in ("src", "scripts", "tests")))
    kode = "import json, test_tampilan as t; print(json.dumps(t.ukur_median_ms()))"
    hasil = subprocess.run([sys.executable, "-c", kode], env=env, capture_output=True, text=True, timeout=120)
    assert hasil.returncode == 0, hasil.stderr[-1500:]
    median = json.loads(hasil.stdout.strip().splitlines()[-1])
    assert max(median) <= 3.0, f"median {median} ms"


def test_klik_mouse_mengenai_tombol_yang_digambar():
    import cv2

    from isyara.tombol import PapanTombol
    t = Tampilan()
    t.susun(FRAME, keadaan(contekan=True))
    papan = object.__new__(PapanTombol)  # tanpa jendela OpenCV
    papan.kotak, papan.antrian, papan.mouse = [], [], (-1, -1)
    papan.atur(t.kotak)
    for kode, x1, y1, x2, y2 in t.kotak:
        papan._mouse(cv2.EVENT_LBUTTONUP, (x1 + x2) // 2, (y1 + y2) // 2, 0, None)
        assert papan.ambil() == kode
    papan._mouse(cv2.EVENT_LBUTTONUP, 640, 300, 0, None)  # klik di tengah video: bukan tombol
    assert papan.ambil() is None


def test_tombol_kamera_di_kelompok_kanan_dan_berganti_saat_mati():
    """Tombol Kamera (k) = tombol pertama kelompok kanan; saat mati labelnya 'Kamera mati' dan ikonnya dicoret."""
    nyala, mati = daftar_tombol("sibi", "bisindo", True, False, True), daftar_tombol("sibi", "bisindo", True, False, False)
    k_nyala = next(x for x in nyala if x.kode == "k")
    k_mati = next(x for x in mati if x.kode == "k")
    assert (k_nyala.teks, k_nyala.jenis, k_nyala.ikon) == ("Kamera", "aktif", "kamera")
    assert (k_mati.teks, k_mati.jenis, k_mati.ikon) == ("Kamera mati", "biasa", "kamera_mati")
    assert "kamera_mati" in tampilan.IKON_CORET
    t = Tampilan()
    t.susun(FRAME, keadaan())
    kode = [k[0] for k in t.kotak]
    x = {k[0]: k[1] for k in t.kotak}
    assert kode.index("k") < kode.index("s")
    assert x["k"] > x["c"] + 200, "tombol Kamera harus di kelompok kanan, terpisah dari tombol subtitle"


def test_kamera_mati_tampil_beda_dan_tombol_tetap_bisa_diklik():
    t = Tampilan()
    a = t.susun(FRAME, keadaan(kamera=True, label=None)).copy()
    b = t.susun(np.zeros_like(FRAME), keadaan(kamera=False, label=None)).copy()
    assert not np.array_equal(a, b)
    assert len(t.kotak) == 10 and any(k[0] == "k" for k in t.kotak)


def _batas_teks_putih(kanvas, y0, y1, x0, x1):
    """Kolom paling kiri & kanan berisi piksel teks putih (subtitle) di area panel bawah."""
    area = kanvas[y0:y1, x0:x1].astype(int)
    putih = (area > 200).all(axis=2).any(axis=0)
    kolom = np.flatnonzero(putih)
    return (x0 + kolom[0], x0 + kolom[-1]) if len(kolom) else None


def test_panel_bawah_ringkas_satu_baris():
    """Permintaan Rama 08-12-2026: tombol & panel bawah lebih ringkas supaya video lebih besar."""
    assert Tampilan.tinggi_bawah(1280) <= 64
    t = Tampilan()
    kanvas = t.susun(FRAME, keadaan())
    tinggi_video = t.area_video[3]
    assert kanvas.shape[0] - tinggi_video <= 64
    assert len({y1 for _, _, y1, _, _ in t.kotak}) == 1, "semua tombol satu baris"
    assert all(y2 - y1 <= 48 for _, _, y1, _, y2 in t.kotak), "tombol ringkas"


@pytest.mark.parametrize("subtitle", ["HALO A", "SAYA SEDANG MENCOBA APLIKASI ISYARA DI DEPAN JURI LOMBA INOVASI UGM"])
def test_subtitle_di_tengah_dan_tidak_menabrak_tombol(subtitle):
    t = Tampilan()
    kanvas = t.susun(FRAME, keadaan(subtitle=subtitle))
    T, L = t.area_video[3], t.area_video[2]
    kiri_akhir = max(x2 for _, x1, _, x2, _ in t.kotak if x2 <= L / 2)
    kanan_awal = min(x1 for _, x1, _, x2, _ in t.kotak if x1 >= L / 2)
    batas = _batas_teks_putih(kanvas, T + 4, kanvas.shape[0] - 4, kiri_akhir + 1, kanan_awal - 1)
    assert batas is not None, "subtitle tidak tergambar"
    kiri, kanan = batas
    assert kiri > kiri_akhir and kanan < kanan_awal, "subtitle menabrak tombol"
    if len(subtitle) < 10:
        assert abs((kiri + kanan) / 2 - L / 2) <= 12, f"subtitle tidak di tengah: {kiri}-{kanan} vs {L / 2}"


@pytest.mark.parametrize("lebar", [640, 1280, 1920])
def test_petunjuk_keyboard_tidak_menabrak_ikon(lebar):
    """Huruf keyboard di pojok kanan atas (mis. "Space", "Bksp") harus muat di samping ikon (22 px di tengah)."""
    t = Tampilan()
    t.susun(np.zeros((int(lebar * 9 / 16), lebar, 3), np.uint8), keadaan())
    _, fk, s = t._tata[1][1]
    for (kode, x1, _, x2, _), tb in zip(t.kotak, keadaan().tombol):
        kiri_petunjuk = x2 - 5 * s - fk.getlength(tb.kunci)
        kanan_ikon = (x1 + x2) / 2 + 12 * s
        assert kiri_petunjuk >= kanan_ikon, f"petunjuk {tb.kunci!r} menabrak ikon tombol {kode!r}"


def test_tombol_deteksi_tepat_di_samping_kamera_dan_berganti_saat_mati():
    """Revisi klien 17-12-2026: deteksi tangan bisa dimatikan (tombol d) sementara kamera tetap menyala."""
    nyala = daftar_tombol("sibi", "bisindo", True, False, True, True)
    mati = daftar_tombol("sibi", "bisindo", True, False, True, False)
    d_nyala = next(x for x in nyala if x.kode == "d")
    d_mati = next(x for x in mati if x.kode == "d")
    assert (d_nyala.teks, d_nyala.jenis, d_nyala.ikon) == ("Deteksi", "aktif", "deteksi")
    assert (d_mati.teks, d_mati.jenis, d_mati.ikon) == ("Deteksi mati", "biasa", "deteksi_mati")
    assert "deteksi_mati" in tampilan.IKON_CORET
    t = Tampilan()
    t.susun(FRAME, keadaan())
    kode = [k[0] for k in t.kotak]
    assert kode.index("d") == kode.index("k") + 1, "tombol Deteksi tepat di samping tombol Kamera"


def test_deteksi_mati_tampil_beda_dan_video_tetap_tampil():
    t = Tampilan()
    lain = "bisindo"
    nyala = Keadaan("sibi", "HALO", daftar_tombol("sibi", lain, True, False, True, True), None, 0.0, 24.0, "", False)
    mati = Keadaan("sibi", "HALO", daftar_tombol("sibi", lain, True, False, True, False), None, 0.0, 24.0, "", False,
                   deteksi=False)
    a = t.susun(FRAME, nyala).copy()
    b = t.susun(FRAME, mati).copy()
    assert not np.array_equal(a, b)
    _, _, L, T = t.area_video
    tengah = b[T // 2 - 20:T // 2 + 20, L // 2 - 20:L // 2 + 20]
    assert (tengah == 90).all(), "video kamera tetap tampil saat deteksi mati"
