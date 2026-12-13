import numpy as np
import pandas as pd
import pytest

from isyara import config, dataset, fitur, model


def tangan_dasar(seed):
    rng = np.random.default_rng(seed)
    t = rng.random((21, 3)).astype(np.float32)
    t[0] = [0.5, 0.8, 0.0]
    t[9] = [0.5, 0.6, 0.0]
    return t


def data_sintetis(penanda=("S01",), per_sesi=20):
    """3 'huruf' dengan bentuk dasar berbeda + sedikit noise, 3 sesi per penanda."""
    rng = np.random.default_rng(0)
    baris = []
    for p in penanda:
        for huruf, seed in [("A", 1), ("B", 2), ("C", 3)]:
            for sesi in (1, 2, 3):
                for _ in range(per_sesi):
                    t = tangan_dasar(seed) + rng.normal(0, 0.005, (21, 3))
                    baris.append([huruf, p, "Right"] + list(t.reshape(63)) + [f"{huruf}/{p}_20261129_00{sesi}"])
    return pd.DataFrame(baris, columns=dataset.KOLOM_DASAR + ["sesi"])  # tanpa kolom rasio = data lama


def test_evaluasi_lintas_sesi_vs_lintas_orang():
    satu = model.evaluasi(data_sintetis())
    assert satu["akurasi"] > 0.95 and "lintas sesi" in satu["jenis_uji"]
    dua = model.evaluasi(data_sintetis(("S01", "S02")))
    assert dua["jenis_uji"] == "lintas orang"


def test_latih_simpan_muat_tebak(tmp_path):
    df = data_sintetis()
    path = model.simpan(model.latih(df), "sibi", {"akurasi": 1.0}, path=tmp_path / "m.joblib")
    paket = model.muat("sibi", path=path)
    label, yakin = model.tebak(paket["model"], tangan_dasar(2))
    assert label == "B" and yakin >= 0.7


def test_model_versi_lama_ditolak(tmp_path, monkeypatch):
    path = model.simpan(model.latih(data_sintetis()), "sibi", {}, path=tmp_path / "m.joblib")
    monkeypatch.setattr(config, "VERSI_FITUR", config.VERSI_FITUR + 1)
    with pytest.raises(RuntimeError, match="Latih ulang"):
        model.muat("sibi", path=path)


def test_pose_perintah_dilatih_dan_ditebak_seperti_huruf(tmp_path):
    rng = np.random.default_rng(1)
    for label, seed in [("A", 1), ("SPASI", 7), ("HAPUS", 8)]:
        for _ in range(3):
            frame = [tangan_dasar(seed) + rng.normal(0, 0.005, (21, 3)) for _ in range(20)]
            dataset.simpan(frame, label, "S01", ["Right"] * 20, akar=tmp_path)
    df = dataset.baca_semua(akar=tmp_path)
    assert set(df.label) == {"A", "SPASI", "HAPUS"}
    pengenal = model.latih(df)
    assert model.tebak(pengenal, tangan_dasar(7))[0] == "SPASI"
    assert model.tebak(pengenal, tangan_dasar(8))[0] == "HAPUS"
