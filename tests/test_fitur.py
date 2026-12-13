import numpy as np
import pytest

from isyara import config, dataset, fitur
from isyara.fitur import normalisasi

BENTUK = slice(0, 31)  # 15 tekuk + 5 renggang + 10 jarak + 1 silang (tanpa 6 angka arah)
ARAH = slice(31, 37)


def tangan_acak(seed=0):
    rng = np.random.default_rng(seed)
    return rng.random((21, 3)).astype(np.float32)


def tangan_contoh():
    """Telapak menghadap kamera, 5 jari lurus ke atas (koordinat 'fisik': x dan y bersatuan sama)."""
    return np.array([
        [0.50, 0.80, 0], [0.42, 0.75, 0], [0.38, 0.70, 0], [0.35, 0.65, 0], [0.33, 0.60, 0],   # jempol
        [0.45, 0.60, 0], [0.45, 0.50, 0], [0.45, 0.45, 0], [0.45, 0.40, 0],                    # telunjuk
        [0.50, 0.60, 0], [0.50, 0.48, 0], [0.50, 0.42, 0], [0.50, 0.37, 0],                    # tengah
        [0.55, 0.61, 0], [0.55, 0.50, 0], [0.55, 0.45, 0], [0.55, 0.41, 0],                    # manis
        [0.59, 0.63, 0], [0.59, 0.55, 0], [0.59, 0.51, 0], [0.59, 0.48, 0],                    # kelingking
    ], dtype=np.float64)


def ke_mediapipe(fisik, rasio):
    """Koordinat fisik -> koordinat MediaPipe (y per TINGGI frame) untuk kamera dengan rasio tinggi/lebar."""
    t = fisik.copy()
    t[:, 1] = t[:, 1] / rasio
    return t.astype(np.float32)


def putar(t, rx, ry, rz):
    a, b, c = np.radians([rx, ry, rz])
    Rx = np.array([[1, 0, 0], [0, np.cos(a), -np.sin(a)], [0, np.sin(a), np.cos(a)]])
    Ry = np.array([[np.cos(b), 0, np.sin(b)], [0, 1, 0], [-np.sin(b), 0, np.cos(b)]])
    Rz = np.array([[np.cos(c), -np.sin(c), 0], [np.sin(c), np.cos(c), 0], [0, 0, 1]])
    return (t - t[0]) @ (Rz @ Ry @ Rx).T + t[0]


# ---------- normalisasi ----------

def test_ukuran_output():
    assert normalisasi(tangan_acak()).shape == (63,)


def test_pergelangan_jadi_nol():
    hasil = normalisasi(tangan_acak()).reshape(21, 3)
    assert np.allclose(hasil[0], 0)


def test_tidak_terpengaruh_posisi_dan_jarak():
    t = tangan_acak()
    digeser_dan_diperbesar = t * 2.5 + np.array([0.3, -0.1, 0.05])
    assert np.allclose(normalisasi(t), normalisasi(digeser_dan_diperbesar), atol=1e-5)


def test_bentuk_salah_ditolak():
    with pytest.raises(ValueError):
        normalisasi(np.zeros((20, 3)))


# ---------- fitur v3 ----------

def test_37_angka():
    assert fitur.fitur_lengkap(tangan_contoh()).shape == (fitur.JUMLAH_FITUR,) == (37,)


@pytest.mark.parametrize("sudut", [(20, 0, 0), (0, 20, 0), (0, 0, 15), (-15, 25, -10)])
def test_tangan_miring_bentuknya_tetap_sama(sudut):
    """Inti perbaikan 07-12-2026: tangan yang dimiringkan tetap dibaca sebagai bentuk yang sama."""
    r = config.RASIO_DATA_LAMA
    asli = fitur.fitur_lengkap(ke_mediapipe(tangan_contoh(), r), r)
    miring = fitur.fitur_lengkap(ke_mediapipe(putar(tangan_contoh(), *sudut), r), r)
    assert np.allclose(asli[BENTUK], miring[BENTUK], atol=1e-4)
    assert not np.allclose(asli[ARAH], miring[ARAH], atol=1e-2)  # arah tangan tetap tercatat


def test_kamera_16_9_dan_4_3_memberi_fitur_sama():
    a = fitur.fitur_lengkap(ke_mediapipe(tangan_contoh(), 360 / 640), 360 / 640)
    b = fitur.fitur_lengkap(ke_mediapipe(tangan_contoh(), 480 / 640), 480 / 640)
    assert np.allclose(a, b, atol=1e-5)


def test_tanpa_koreksi_rasio_kamera_4_3_berbeda():
    """Bukti masalah lama: rekaman 16:9 dan kamera 4:3 terlihat beda kalau rasio diabaikan."""
    a = fitur.fitur_lengkap(ke_mediapipe(tangan_contoh(), 360 / 640), 360 / 640)
    b = fitur.fitur_lengkap(ke_mediapipe(tangan_contoh(), 480 / 640), 360 / 640)
    assert not np.allclose(a[BENTUK], b[BENTUK], atol=1e-2)


def test_tangan_kiri_dicerminkan_sama_dengan_kanan():
    kanan = tangan_contoh()
    kiri = kanan.copy()
    kiri[:, 0] = 1 - kiri[:, 0]  # bayangan cermin (pemakai kidal)
    assert np.allclose(fitur.fitur_lengkap(kanan), fitur.fitur_lengkap(kiri, cermin=True), atol=1e-5)
    assert np.allclose(fitur.untuk_sistem("sibi", [kiri], 1.0, ["Left"]), fitur.fitur_lengkap(kanan, 1.0), atol=1e-5)


def test_tanda_silang_r_tetap_terbaca_saat_miring():
    t = tangan_contoh()
    assert fitur.fitur_lengkap(t)[30] > 0  # tidak bersilang
    t[8, 0], t[12, 0] = 0.53, 0.47  # ujung telunjuk & tengah bertukar (huruf R)
    assert fitur.fitur_lengkap(t)[30] < 0
    assert fitur.fitur_lengkap(putar(t, 15, -20, 25))[30] < 0


def test_jari_renggang_v_beda_dari_rapat_u():
    u = tangan_contoh()
    v = u.copy()
    v[6:9, 0] -= [0.02, 0.04, 0.06]   # telunjuk condong ke kiri
    v[10:13, 0] += [0.02, 0.04, 0.06]  # tengah condong ke kanan
    renggang_telunjuk_tengah = 15 + 4
    assert fitur.fitur_lengkap(v)[renggang_telunjuk_tengah] > fitur.fitur_lengkap(u)[renggang_telunjuk_tengah] + 0.3


# ---------- rasio kamera di rekaman ----------

def test_rasio_kamera_disimpan_dan_file_lama_dianggap_16_9(tmp_path):
    dataset.simpan([tangan_contoh()], "A", "S01", ["Right"], akar=tmp_path, rasio=0.75)
    lama = tmp_path / "sibi" / "B"
    lama.mkdir(parents=True)
    baris = ["B", "S01", "Right"] + [f"{v:.6f}" for v in tangan_contoh().reshape(63)]
    (lama / "S01_20261129_001.csv").write_text(",".join(dataset.KOLOM_DASAR) + "\n" + ",".join(baris) + "\n")
    df = dataset.baca_semua("sibi", tmp_path).set_index("label")
    assert df.loc["A", "rasio"] == pytest.approx(0.75)
    assert df.loc["B", "rasio"] == pytest.approx(config.RASIO_DATA_LAMA)
