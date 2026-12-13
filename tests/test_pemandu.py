import pytest

from isyara.pemandu import Pemandu, urai_huruf


def test_urai_huruf():
    assert urai_huruf("A-Z")[0] == "A" and len(urai_huruf("A-Z")) == 26
    assert urai_huruf("m-p, s") == ["M", "N", "O", "P", "S"]
    assert urai_huruf("A,A,B") == ["A", "B"]
    for salah in ["Z-A", "1", "", "AA"]:
        with pytest.raises(ValueError):
            urai_huruf(salah)


def test_otomatis_pindah_setelah_sesi_cukup():
    p = Pemandu(["A", "B"], sesi_per_huruf=2)
    assert p.huruf == "A" and p.selesai_satu_sesi() is False and p.sesi_sekarang == 1
    assert p.selesai_satu_sesi() is True and p.huruf == "B"
    assert not p.semua_selesai
    p.selesai_satu_sesi(); p.selesai_satu_sesi()
    assert p.semua_selesai and p.huruf == "B"  # huruf terakhir: tetap di B


def test_lanjut_mundur_tidak_keluar_batas():
    p = Pemandu(["A", "B"])
    assert p.mundur() is False and p.lanjut() is True and p.lanjut() is False and p.huruf == "B"


def test_petunjuk_variasi_berganti_tiap_sesi():
    p = Pemandu(["A"], sesi_per_huruf=3)
    pertama = p.petunjuk_variasi
    p.selesai_satu_sesi()
    assert p.petunjuk_variasi != pertama


def test_pose_perintah_bisa_direkam():
    assert urai_huruf("spasi, hapus") == ["SPASI", "HAPUS"]
    assert urai_huruf("A-C,SPASI") == ["A", "B", "C", "SPASI"]
    with pytest.raises(ValueError):
        urai_huruf("ENTER")
