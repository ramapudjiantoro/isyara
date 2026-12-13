from datetime import date

import numpy as np
import pytest

from isyara import dataset


def titik(seed):
    return np.random.default_rng(seed).random((21, 3)).astype(np.float32)


def test_simpan_lalu_baca_kembali(tmp_path):
    p1 = dataset.simpan([titik(0), titik(1)], "A", "S01", ["Right", "Right"], akar=tmp_path)
    p2 = dataset.simpan([titik(2)], "A", "S01", ["Left"], akar=tmp_path)
    assert p1.name.endswith("_001.csv") and p2.name.endswith("_002.csv")  # tidak menimpa
    df = dataset.baca_semua(akar=tmp_path)
    assert len(df) == 3 and list(df.columns) == dataset.KOLOM + ["sesi"]
    assert set(df.sesi) == {f"A/{p1.stem}", f"A/{p2.stem}"}
    asli = titik(0).reshape(63)
    assert np.allclose(df.loc[0, dataset.KOLOM_TITIK].to_numpy(float), asli, atol=1e-5)
    assert dataset.ringkasan(akar=tmp_path) == {"A": {"S01": 3}}


def test_file_berikutnya_urut(tmp_path):
    (tmp_path / "S02_20261201_007.csv").write_text("x")
    assert dataset.file_berikutnya(tmp_path, "S02", date(2026, 12, 1)).name == "S02_20261201_008.csv"
    assert dataset.file_berikutnya(tmp_path, "S02", date(2026, 12, 2)).name == "S02_20261202_001.csv"


@pytest.mark.parametrize("salah", ["Rama", "S1", "s01", ""])
def test_penanda_harus_kode(salah):
    with pytest.raises(ValueError):
        dataset.cek_penanda(salah)


def test_label_tidak_boleh_aneh():
    assert dataset.cek_label(" Terima kasih ") == "Terima kasih"
    with pytest.raises(ValueError):
        dataset.cek_label("a/b")


def test_simpan_kosong_ditolak(tmp_path):
    with pytest.raises(ValueError):
        dataset.simpan([], "A", "S01", [], akar=tmp_path)


def test_sistem_memisahkan_folder(tmp_path):
    p1 = dataset.simpan([titik(0)], "A", "S01", ["Right"], sistem="sibi", akar=tmp_path)
    p2 = dataset.simpan([titik(1)], "A", "S01", ["Right"], sistem="BISINDO", akar=tmp_path)
    assert p1.parent == tmp_path / "sibi" / "A" and p2.parent == tmp_path / "bisindo" / "A"
    assert len(dataset.baca_semua("sibi", akar=tmp_path)) == 1
    with pytest.raises(ValueError):
        dataset.cek_sistem("asl")
