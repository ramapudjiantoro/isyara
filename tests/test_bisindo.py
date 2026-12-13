"""BISINDO: data dan fitur dua tangan, tanpa webcam."""
import sys
from pathlib import Path

import numpy as np
import pytest

from isyara import config, dataset, fitur, model

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))


def tangan(seed, geser_x=0.0):
    """Tangan sintetis dengan bentuk dari seed, digeser ke kiri/kanan layar."""
    t = np.random.default_rng(seed).random((21, 3)).astype(np.float32) * 0.2
    t[0] = [0.0, 0.2, 0.0]
    t[9] = [0.0, 0.0, 0.0]
    t[:, 0] += geser_x
    return t


def test_fitur_dua_tangan_103_dan_urutan_kiri_kanan():
    kiri, kanan = tangan(1, 0.3), tangan(2, 0.7)
    a = fitur.fitur_dua_tangan([kiri, kanan])
    b = fitur.fitur_dua_tangan([kanan, kiri])  # urutan dari MediaPipe tidak berpengaruh
    assert a.shape == (fitur.JUMLAH_FITUR_DUA,) == (103,)
    assert np.allclose(a, b)
    assert a[-1] == 2 and a[2 * 37] > 0  # tangan kanan-layar berada di kanan pergelangan kiri


def test_fitur_satu_tangan_bagian_kedua_nol():
    v = fitur.fitur_dua_tangan([tangan(1, 0.5)])
    assert v[-1] == 1
    assert np.allclose(v[37:-1], 0)
    assert np.allclose(v[:37], fitur.fitur_lengkap(tangan(1, 0.5)))


def test_fitur_sibi_tidak_berubah():
    t = tangan(3)
    # tanpa rasio: dianggap kamera data lama (16:9)
    assert np.allclose(fitur.untuk_sistem("sibi", [t]), fitur.fitur_lengkap(t, config.RASIO_DATA_LAMA))


def test_csv_bisindo_simpan_baca_1_dan_2_tangan(tmp_path):
    frame = [[tangan(1, 0.3), tangan(2, 0.7)], [tangan(1, 0.3)]]
    sisi = [["Left", "Right"], ["Left"]]
    p = dataset.simpan(frame, "A", "S01", sisi, sistem="bisindo", akar=tmp_path)
    assert p.parent == tmp_path / "bisindo" / "A"
    df = dataset.baca_semua("bisindo", akar=tmp_path)
    assert list(df.columns) == dataset.KOLOM_DUA + ["sesi"]
    assert list(model.jumlah_tangan(df)) == [2, 1]
    daftar = dataset.tangan_per_baris(df, "bisindo")
    assert len(daftar[0]) == 2 and len(daftar[1]) == 1
    assert np.allclose(daftar[0][1], tangan(2, 0.7), atol=1e-5)


def test_csv_sibi_tetap_satu_tangan(tmp_path):
    p = dataset.simpan([tangan(1)], "A", "S01", ["Right"], sistem="sibi", akar=tmp_path)
    assert p.read_text(encoding="utf-8").splitlines()[0].split(",") == dataset.KOLOM
    with pytest.raises(ValueError, match="1-1 tangan"):
        dataset.simpan([[tangan(1), tangan(2)]], "A", "S01", [["Left", "Right"]], akar=tmp_path)


def rekam_sintetis(akar, penanda="S01", hilang_per_sesi=0):
    """A dan B dua tangan (bentuk beda), C satu tangan, SPASI & HAPUS satu tangan."""
    rng = np.random.default_rng(5)
    resep = {"A": [(1, 0.3), (2, 0.7)], "B": [(3, 0.3), (4, 0.7)], "C": [(5, 0.5)],
             "SPASI": [(7, 0.5)], "HAPUS": [(8, 0.5)]}
    for label, isi in resep.items():
        for _ in range(3):
            frame, sisi = [], []
            for i in range(20):
                t = [tangan(s, g) + rng.normal(0, 0.003, (21, 3)) for s, g in isi]
                if len(t) == 2 and i < hilang_per_sesi:
                    t = t[:1]  # tangan kedua sesaat tidak terlihat
                frame.append(t)
                sisi.append(["Left", "Right"][:len(t)])
            dataset.simpan(frame, label, penanda, sisi, sistem="bisindo", akar=akar)


def test_frame_tangan_hilang_ikut_dilatih(tmp_path):
    """Frame A yang tangan keduanya hilang tetap dikenali sebagai A (di aplikasi frame itu juga muncul)."""
    rekam_sintetis(tmp_path, hilang_per_sesi=6)
    pengenal = model.latih(dataset.baca_semua("bisindo", akar=tmp_path), "bisindo")
    assert model.tebak(pengenal, [tangan(1, 0.3)], "bisindo")[0] == "A"
    assert model.tebak(pengenal, [tangan(1, 0.3), tangan(2, 0.7)], "bisindo")[0] == "A"


def test_latih_simpan_muat_tebak_bisindo(tmp_path):
    rekam_sintetis(tmp_path)
    df = dataset.baca_semua("bisindo", akar=tmp_path)
    assert model.evaluasi(df, "bisindo")["akurasi"] > 0.95
    path = model.simpan(model.latih(df, "bisindo"), "bisindo", {}, path=tmp_path / "b.joblib")
    paket = model.muat("bisindo", path=path)
    assert paket["versi_fitur"] == f"{config.VERSI_FITUR}+2t{config.VERSI_DUA_TANGAN}"
    pengenal = paket["model"]
    assert model.tebak(pengenal, [tangan(2, 0.7), tangan(1, 0.3)], "bisindo")[0] == "A"
    assert model.tebak(pengenal, [tangan(3, 0.3), tangan(4, 0.7)], "bisindo")[0] == "B"
    assert model.tebak(pengenal, [tangan(5, 0.5)], "bisindo")[0] == "C"
    assert model.tebak(pengenal, tangan(8, 0.5), "bisindo")[0] == "HAPUS"  # satu array juga diterima


def test_model_bisindo_ditolak_kalau_versi_dua_tangan_berubah(tmp_path, monkeypatch):
    rekam_sintetis(tmp_path)
    df = dataset.baca_semua("bisindo", akar=tmp_path)
    path = model.simpan(model.latih(df, "bisindo"), "bisindo", {}, path=tmp_path / "b.joblib")
    monkeypatch.setattr(config, "VERSI_DUA_TANGAN", config.VERSI_DUA_TANGAN + 1)
    with pytest.raises(RuntimeError, match="--sistem bisindo"):
        model.muat("bisindo", path=path)


def test_tombol_m_ganti_sistem():
    pytest.importorskip("cv2")
    pytest.importorskip("mediapipe")
    import jalankan

    assert jalankan.sistem_berikutnya("sibi", {"sibi": 1, "bisindo": 1}) == "bisindo"
    assert jalankan.sistem_berikutnya("bisindo", {"sibi": 1, "bisindo": 1}) == "sibi"
    assert jalankan.sistem_berikutnya("sibi", {"sibi": 1}) == "sibi"  # BISINDO belum dilatih


def hasil_mediapipe(n):
    from types import SimpleNamespace as NS
    tangan_palsu = [NS(landmark=[NS(x=float(x), y=float(y), z=float(z)) for x, y, z in tangan(i)]) for i in range(n)]
    return NS(multi_hand_landmarks=tangan_palsu or None,
              multi_handedness=[NS(classification=[NS(label="Right")])] * n or None)


@pytest.mark.parametrize("sistem,n,harus", [
    ("bisindo", 0, 0), ("bisindo", 1, 1), ("bisindo", 2, 2), ("bisindo", 3, 0),  # 3 tangan: dilewati (T20)
    ("sibi", 0, 0), ("sibi", 1, 1), ("sibi", 2, 1),
])
def test_tangan_terbaca_tidak_pernah_melebihi_batas(sistem, n, harus):
    titik, sisi = fitur.tangan_terbaca(hasil_mediapipe(n), sistem)
    assert len(titik) == len(sisi) == harus


def test_simpan_gagal_tidak_meninggalkan_file(tmp_path):
    baik, buruk = [tangan(1), tangan(2)], [tangan(1), tangan(2), tangan(3)]
    with pytest.raises(ValueError, match="dapat 3"):
        dataset.simpan([baik, buruk], "H", "S01", [["Left", "Right"], ["Left", "Right", "Right"]],
                       sistem="bisindo", akar=tmp_path)
    assert not list(tmp_path.rglob("*.csv"))
