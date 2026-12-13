"""Pembaruan program (ZIP), kembali ke versi sebelumnya, dan penyalinan data bawaan."""
import json
import zipfile

import pytest

from isyara import config, lingkungan, pembaruan


def rumah_terpasang(tmp_path, versi="1.0.0"):
    rumah = tmp_path / "Isyara"
    (rumah / "app" / versi / "src" / "isyara").mkdir(parents=True)
    (rumah / "app" / versi / "src" / "isyara" / "__init__.py").write_text(f'__version__ = "{versi}"\n')
    (rumah / "aktif.txt").write_text(versi)
    (rumah / "runtime.json").write_text(json.dumps({"runtime": 1}))
    return rumah


def zip_pembaruan(path, versi, butuh_runtime=1, isi_tambahan=None):
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("versi.json", json.dumps({"versi": versi, "butuh_runtime": butuh_runtime}))
        z.writestr("app/src/isyara/__init__.py", f'__version__ = "{versi}"\n')
        for nama, isi in (isi_tambahan or {}).items():
            z.writestr(nama, isi)
    return path


def test_pasang_lalu_kembali(tmp_path):
    rumah = rumah_terpasang(tmp_path)
    zp = zip_pembaruan(tmp_path / "p.zip", "1.0.1")
    assert pembaruan.pasang_zip(zp, rumah, pembaruan.sha256(zp)) == "1.0.1"
    assert pembaruan.versi_aktif(rumah) == "1.0.1"
    assert (rumah / "app" / "1.0.1" / "src" / "isyara" / "__init__.py").is_file()
    assert pembaruan.kembali_ke_sebelumnya(rumah) == "1.0.0"
    assert pembaruan.versi_aktif(rumah) == "1.0.0"


def test_hanya_dua_versi_disimpan(tmp_path):
    rumah = rumah_terpasang(tmp_path)
    for v in ("1.0.1", "1.0.2", "1.0.3"):
        pembaruan.pasang_zip(zip_pembaruan(tmp_path / f"{v}.zip", v), rumah)
    assert sorted(p.name for p in (rumah / "app").iterdir()) == ["1.0.2", "1.0.3"]


def test_pasang_ulang_versi_sama_tidak_membuang_versi_sebelumnya(tmp_path):
    rumah = rumah_terpasang(tmp_path)
    pembaruan.pasang_zip(zip_pembaruan(tmp_path / "a.zip", "1.0.1"), rumah)
    pembaruan.pasang_zip(zip_pembaruan(tmp_path / "b.zip", "1.0.1"), rumah)
    assert sorted(p.name for p in (rumah / "app").iterdir()) == ["1.0.0", "1.0.1"]


@pytest.mark.parametrize("kasus,pesan", [
    ("bukan_zip", "bukan ZIP"), ("tanpa_versi", "versi.json"), ("sha_salah", "sha256"),
    ("runtime_baru", "installer lengkap"), ("tanpa_kode", "tidak lengkap"), ("path_aneh", "tidak wajar"),
])
def test_paket_salah_ditolak_dan_versi_aktif_tetap(tmp_path, kasus, pesan):
    rumah = rumah_terpasang(tmp_path)
    zp = tmp_path / "p.zip"
    sha = None
    if kasus == "bukan_zip":
        zp.write_bytes(b"bukan zip")
    elif kasus == "tanpa_versi":
        with zipfile.ZipFile(zp, "w") as z:
            z.writestr("app/src/isyara/__init__.py", "")
    elif kasus == "sha_salah":
        zip_pembaruan(zp, "1.0.1")
        sha = "0" * 64
    elif kasus == "runtime_baru":
        zip_pembaruan(zp, "1.0.1", butuh_runtime=2)
    elif kasus == "tanpa_kode":
        with zipfile.ZipFile(zp, "w") as z:
            z.writestr("versi.json", json.dumps({"versi": "1.0.1"}))
            z.writestr("app/README.md", "x")
    else:
        zip_pembaruan(zp, "1.0.1", isi_tambahan={"app/../../jahat.txt": "x"})
    with pytest.raises(pembaruan.GagalPerbarui, match=pesan):
        pembaruan.pasang_zip(zp, rumah, sha)
    assert pembaruan.versi_aktif(rumah) == "1.0.0"
    assert not (tmp_path / "jahat.txt").exists()


def test_versi_dibandingkan_sebagai_angka():
    assert pembaruan.ada_versi_baru({"versi": "1.0.10"}, "1.0.9")
    assert not pembaruan.ada_versi_baru({"versi": "1.0.0"}, "1.0.0")


def test_tanpa_alamat_pembaruan_pesan_jelas(tmp_path):
    rumah = rumah_terpasang(tmp_path)
    (rumah / "rilis.json").write_text(json.dumps({"url_manifest": ""}))
    with pytest.raises(pembaruan.GagalPerbarui, match="Perbarui dari file"):
        pembaruan.perbarui_dari_internet(rumah)


def test_data_bawaan_disalin_sekali_dan_tidak_menimpa(tmp_path, monkeypatch):
    bawaan, data = tmp_path / "bawaan", tmp_path / "data"
    for nama in ("data/raw/sibi/A/S01_1.csv", "models/sibi.joblib", "audio/a.wav"):
        (bawaan / nama).parent.mkdir(parents=True, exist_ok=True)
        (bawaan / nama).write_text("bawaan")
    monkeypatch.setattr(lingkungan, "BAWAAN", bawaan)
    monkeypatch.setattr(config, "DATA", data)
    monkeypatch.setattr(lingkungan, "PENANDA_BAWAAN", data / "bawaan_sudah_disalin.json")
    (data / "models").mkdir(parents=True)
    (data / "models" / "sibi.joblib").write_text("milik pengguna")

    assert lingkungan.siapkan_data() == ["data/raw", "models", "audio"]
    assert (data / "models" / "sibi.joblib").read_text() == "milik pengguna"  # tidak ditimpa
    assert (data / "data/raw/sibi/A/S01_1.csv").is_file()

    (data / "data/raw/sibi/A/S01_1.csv").unlink()  # mis. diarsipkan lewat Rekam Ulang
    (data / "audio/a.wav").unlink()
    assert lingkungan.siapkan_data() == ["audio"]  # rekaman tidak muncul lagi, suara dilengkapi
    assert not (data / "data/raw/sibi/A/S01_1.csv").exists() and (data / "audio/a.wav").is_file()
