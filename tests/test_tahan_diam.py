"""T37 (08-12-2026): huruf tidak boleh keluar sebelum pose benar-benar terbentuk.

- PemantauGerak: frame dihitung hanya kalau bentuk tangan sudah DIAM.
- model.kalibrasi: batas "diam" dihitung dari rekaman (huruf yang ditahan).
- Ujung-ke-ujung: tangan yang berpindah pelan dari A ke B tidak memunculkan huruf lain di tengah jalan.
"""
import numpy as np

from isyara import fitur, model
from isyara.penyaring import PemantauGerak, Penyaring, Perangkai
from test_model import data_sintetis, tangan_dasar


def bentuk(t):
    return fitur.bentuk_tangan([t], 0.5625)


def test_perubahan_bentuk_nol_untuk_tangan_sama_dan_inf_kalau_jumlah_tangan_beda():
    a = bentuk(tangan_dasar(1))
    assert fitur.perubahan_bentuk(a, a) == 0
    assert fitur.perubahan_bentuk(a, a + a) == float("inf")
    assert fitur.perubahan_bentuk(a, bentuk(tangan_dasar(2))) > 0.1


def test_pemantau_diam_setelah_jeda_dan_bergerak_saat_bentuk_berubah():
    p = PemantauGerak(batas=0.05, jeda=5)
    a, b = tangan_dasar(1), tangan_dasar(2)
    hasil = [p.tambah(bentuk(a)) for _ in range(8)]
    assert hasil[:5] == [False] * 5 and all(hasil[5:])  # butuh 5 frame riwayat dulu
    langkah = [p.tambah(bentuk((1 - w) * a + w * b)) for w in np.linspace(0, 1, 10)]
    assert not any(langkah[2:]), "tangan berganti bentuk harus dianggap bergerak"
    assert p.tambah([]) is False and len(p.riwayat) == 0  # tangan hilang: mulai lagi dari awal


def test_pemantau_tanpa_batas_seperti_dulu():
    p = PemantauGerak(batas=None)
    assert p.tambah(bentuk(tangan_dasar(1))) is True  # model lama tanpa kalibrasi: selalu dihitung


def test_kalibrasi_dari_rekaman():
    df = data_sintetis()
    k = model.kalibrasi(df, "sibi")
    # data sintetis: getaran kecil saat ditahan -> batas kecil, jauh di bawah beda bentuk antar-huruf
    beda_huruf = fitur.perubahan_bentuk(fitur.bentuk_tangan([tangan_dasar(1)]), fitur.bentuk_tangan([tangan_dasar(3)]))
    assert 0 < k["batas_gerak"] < beda_huruf / 4  # sintetis: 0,60 vs 4,18


def test_ujung_ke_ujung_peralihan_pelan_tidak_memunculkan_huruf_nyasar():
    """A ditahan -> berubah pelan ke C (melewati bentuk-bentuk antara, ±1 detik) -> C ditahan."""
    df = data_sintetis()
    pengenal = model.latih(df)
    k = model.kalibrasi(df, "sibi")
    a, c = tangan_dasar(1), tangan_dasar(3)
    urutan = [a] * 20 + [(1 - w) * a + w * c for w in np.linspace(0, 1, 22)[1:-1]] + [c] * 20

    def jalankan(batas_gerak):
        pemantau, penyaring, perangkai = PemantauGerak(batas_gerak), Penyaring(), Perangkai()
        for i, t in enumerate(urutan):
            label, yakin = model.tebak(pengenal, t)
            diam = pemantau.tambah(fitur.bentuk_tangan([t]))
            perangkai.tambah(penyaring.tambah(label, yakin if diam else 0.0), waktu=i / 20)
        return perangkai.teks

    assert jalankan(k["batas_gerak"]) == "AC"
    lama = jalankan(None)
    assert lama.startswith("A") and lama.endswith("C")  # cara lama: bisa saja ada huruf nyasar di tengah
