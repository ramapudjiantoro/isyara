import pytest

from isyara import suara


def test_nama_berkas_stabil_dan_aman():
    a = suara.nama_berkas("Halo, Apa Kabar?")
    assert a == suara.nama_berkas("Halo, Apa Kabar?")
    assert a.startswith("halo-apa-kabar_") and a.endswith(".wav")
    assert suara.nama_berkas("halo") != suara.nama_berkas("Halo")  # teks beda → file beda


def test_cache_dipakai_tanpa_powershell(tmp_path, monkeypatch):
    path = tmp_path / suara.nama_berkas("terima kasih")
    path.write_bytes(b"RIFF" + b"\x00" * 100)

    def jangan_dipanggil(*a, **k):
        raise AssertionError("PowerShell tidak boleh dipanggil kalau cache ada")

    monkeypatch.setattr(suara.subprocess, "run", jangan_dipanggil)
    assert suara.buat_wav("terima kasih", folder=tmp_path) == path


def test_cache_rusak_dibuat_ulang(tmp_path, monkeypatch):
    path = tmp_path / suara.nama_berkas("halo")
    path.write_bytes(b"bukan wav")
    monkeypatch.setattr(suara.sys, "platform", "linux")
    with pytest.raises(RuntimeError, match="hanya bisa di Windows"):
        suara.buat_wav("halo", folder=tmp_path)


def test_ucapkan_latar_tidak_memblokir_dan_memutar_dari_cache(tmp_path, monkeypatch):
    import threading
    import time

    path = tmp_path / suara.nama_berkas("isyara")
    path.write_bytes(b"RIFF" + b"\x00" * 100)
    boleh_jalan, diputar = threading.Event(), []

    def putar_lambat(p, tunggu=False):
        boleh_jalan.wait(2)
        diputar.append(p)

    monkeypatch.setattr(suara, "putar", putar_lambat)
    mulai = time.perf_counter()
    t = suara.ucapkan_latar("isyara", folder=tmp_path)
    assert time.perf_counter() - mulai < 0.1  # loop video tidak menunggu
    boleh_jalan.set()
    t.join(2)
    assert diputar == [path]


def test_ucapkan_latar_gagal_tidak_membuat_crash(tmp_path, monkeypatch):
    monkeypatch.setattr(suara.sys, "platform", "linux")  # tidak bisa membuat WAV baru
    pesan = []
    suara.ucapkan_latar("kata baru", folder=tmp_path, saat_gagal=pesan.append).join(2)
    assert pesan and "gagal" in pesan[0]
