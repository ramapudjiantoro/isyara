"""CRUD isyarat kata, perangkai kata, latih ulang, cadangan model, dan suara yang tahan gagal."""
import numpy as np
import pytest

from isyara import config, dataset, kosakata, model, pelatih, suara
from isyara.penyaring import Kejadian, Perangkai


def tangan(seed):
    rng = np.random.default_rng(seed)
    t = rng.random((21, 3)).astype(np.float32)
    t[0], t[9] = [0.5, 0.8, 0.0], [0.5, 0.6, 0.0]
    return t


def rekam_palsu(akar, sistem, label, seed, penanda="S01", sesi=3, frame=60):
    rng = np.random.default_rng(seed + 100)
    for _ in range(sesi):
        titik = [tangan(seed) + rng.normal(0, 0.004, (21, 3)) for _ in range(frame)]
        dataset.simpan(titik, label, penanda, ["Right"] * frame, sistem=sistem, akar=akar)


# ---------- CRUD ----------

def test_tambah_ubah_hapus_pulihkan(tmp_path):
    akar = tmp_path / "data" / "raw"
    i = kosakata.tambah("sibi", "  halo ", akar)
    assert i == "K001" and kosakata.teks("sibi", i, akar) == "HALO"
    assert kosakata.tambah("sibi", "terima kasih", akar) == "K002"
    rekam_palsu(akar, "sibi", i, 1, sesi=1)

    assert kosakata.ubah_teks("sibi", i, "hallo", akar) == "HALLO"
    assert kosakata.peta_teks("sibi", akar) == {"K001": "HALLO", "K002": "TERIMA KASIH"}

    kosakata.hapus("sibi", i, akar)
    assert "K001" not in kosakata.muat("sibi", akar) and not (akar / "sibi" / "K001").exists()
    sampah = kosakata.daftar_sampah("sibi", akar)
    assert sampah[0]["teks"] == "HALLO"
    assert kosakata.id_berikutnya("sibi", akar) == "K003"  # ID di sampah tidak dipakai ulang

    assert kosakata.pulihkan("sibi", sampah[0]["nama"], akar) == "K001"
    assert kosakata.teks("sibi", "K001", akar) == "HALLO"
    assert len(list((akar / "sibi" / "K001").glob("*.csv"))) == 1
    assert kosakata.daftar_sampah("sibi", akar) == []


def test_sistem_terpisah(tmp_path):
    akar = tmp_path / "raw"
    kosakata.tambah("sibi", "halo", akar)
    assert kosakata.muat("bisindo", akar) == {}
    assert kosakata.tambah("bisindo", "halo", akar) == "K001"  # boleh: sistem lain


@pytest.mark.parametrize("salah", ["", "   ", "A", "spasi", "HAPUS", "halo!", "x" * 31, "-halo"])
def test_teks_tidak_valid_ditolak(tmp_path, salah):
    with pytest.raises(ValueError):
        kosakata.tambah("sibi", salah, tmp_path)


def test_teks_kembar_ditolak_tapi_ubah_ke_teks_sendiri_boleh(tmp_path):
    a = kosakata.tambah("sibi", "halo", tmp_path)
    kosakata.tambah("sibi", "makan", tmp_path)
    with pytest.raises(ValueError, match="sudah ada"):
        kosakata.tambah("sibi", "Halo", tmp_path)
    with pytest.raises(ValueError, match="sudah ada"):
        kosakata.ubah_teks("sibi", a, "makan", tmp_path)
    assert kosakata.ubah_teks("sibi", a, "halo", tmp_path) == "HALO"


def test_bawaan_tidak_bisa_dihapus_atau_diganti(tmp_path):
    for i in ("A", "SPASI"):
        with pytest.raises(ValueError, match="bawaan"):
            kosakata.hapus("sibi", i, tmp_path)
        with pytest.raises(ValueError, match="bawaan"):
            kosakata.ubah_teks("sibi", i, "XYZ", tmp_path)


def test_arsipkan_rekaman_untuk_rekam_ulang(tmp_path):
    akar = tmp_path / "data" / "raw"
    rekam_palsu(akar, "sibi", "A", 1, sesi=2)
    assert kosakata.arsipkan_rekaman("sibi", "A", akar) == 2
    assert not list((akar / "sibi" / "A").glob("*.csv"))
    assert len(list(kosakata.folder_arsip("sibi", akar).rglob("*.csv"))) == 2
    assert kosakata.arsipkan_rekaman("sibi", "A", akar) == 0


def test_rekam_ulang_hanya_mengarsipkan_rekaman_lama(tmp_path):
    akar = tmp_path / "data" / "raw"
    rekam_palsu(akar, "sibi", "B", 2, sesi=2)
    lama = kosakata.file_rekaman("sibi", "B", akar)
    rekam_palsu(akar, "sibi", "B", 2, sesi=1)  # rekaman baru
    assert kosakata.arsipkan_rekaman("sibi", "B", akar, hanya=lama) == 2
    assert len(kosakata.file_rekaman("sibi", "B", akar)) == 1


def test_daftar_untuk_layar_kelola(tmp_path):
    akar = tmp_path / "raw"
    i = kosakata.tambah("sibi", "halo", akar)
    rekam_palsu(akar, "sibi", "A", 1, sesi=2, frame=10)
    baris = {b["id"]: b for b in kosakata.daftar("sibi", akar, kelas_model=["A"])}
    assert len(baris) == 26 + 2 + 1
    assert baris["A"]["frame"] == 20 and baris["A"]["sesi"] == 2 and baris["A"]["di_model"]
    assert baris[i]["teks"] == "HALO" and baris[i]["jenis"] == "kata" and baris[i]["frame"] == 0
    assert list(baris)[-1] == i  # kata di urutan terakhir


def test_rekaman_kata_tidak_terbaca_sebagai_kosakata_json(tmp_path):
    akar = tmp_path / "raw"
    kosakata.tambah("sibi", "halo", akar)
    rekam_palsu(akar, "sibi", "A", 1, sesi=1, frame=5)
    assert set(dataset.baca_semua("sibi", akar).label) == {"A"}


# ---------- perangkai ----------

def test_kata_ditulis_utuh_dengan_spasi_dan_dihapus_utuh():
    r = Perangkai(teks_kata={"K001": "HALO"})
    r.tambah("B"); r.tambah(None); r.tambah("U")
    assert r.tambah("K001") == Kejadian("kata", "HALO")
    assert r.teks == "BU HALO "
    r.tambah("D")
    assert r.teks == "BU HALO D"
    r.hapus(); assert r.teks == "BU HALO "
    assert r.hapus() == Kejadian("hapus", "HALO ")
    assert r.teks == "BU "
    assert r.spasi() is None  # sudah berakhir spasi


def test_kata_di_awal_dan_berturut_turut():
    r = Perangkai(teks_kata={"K001": "HALO", "K002": "APA KABAR"}, jeda_min=1)
    r.tambah("K001"); r.tambah(None); r.tambah("K002")
    assert r.teks == "HALO APA KABAR "


def test_subtitle_panjang_dipotong_dari_depan():
    r = Perangkai(panjang_maks=10, jeda_min=1)
    for h in "ABCDEFGHIJKLMNOP":
        r.tambah(h); r.tambah(None)
    assert r.teks == "GHIJKLMNOP"


# ---------- latih ulang & evaluasi ----------

def test_kata_baru_ikut_dilatih_dan_dikenali(tmp_path, monkeypatch):
    akar = tmp_path / "data" / "raw"
    monkeypatch.setattr(config, "DATA", tmp_path)
    monkeypatch.setattr(config, "MODELS", tmp_path / "models")
    for huruf, seed in [("A", 1), ("B", 2)]:
        rekam_palsu(akar, "sibi", huruf, seed)
    halo = kosakata.tambah("sibi", "halo", akar)
    rekam_palsu(akar, "sibi", halo, 3)

    hasil = pelatih.latih("sibi", akar, catat=lambda *_: None)
    assert hasil["label"] == ["A", "B", "K001"] and hasil["uji"]["akurasi"] > 0.95
    pelatih.simpan(hasil, catat=lambda *_: None)
    paket = model.muat("sibi")
    assert model.tebak(paket["model"], tangan(3), "sibi")[0] == "K001"
    assert "HALO" in " ".join(pelatih.ringkas(hasil, kosakata.peta_teks("sibi", akar)))
    assert (tmp_path / "docs" / "04-eksperimen.md").is_file()


def test_isyarat_kurang_data_dilewati(tmp_path):
    akar = tmp_path / "raw"
    rekam_palsu(akar, "sibi", "A", 1)
    rekam_palsu(akar, "sibi", "B", 2)
    rekam_palsu(akar, "sibi", "C", 3, sesi=1, frame=10)  # 10 frame < MIN_FRAME_PER_ISYARAT
    hasil = pelatih.latih("sibi", akar, catat=lambda *_: None)
    assert hasil["dilewati"] == ["C"] and "C" not in hasil["label"]


def test_kurang_data_pesan_jelas(tmp_path):
    with pytest.raises(pelatih.KurangData, match="Belum ada rekaman"):
        pelatih.latih("sibi", tmp_path / "raw", catat=lambda *_: None)
    rekam_palsu(tmp_path / "raw", "sibi", "A", 1)
    with pytest.raises(pelatih.KurangData, match="Minimal 2"):
        pelatih.latih("sibi", tmp_path / "raw", catat=lambda *_: None)


def test_kata_satu_orang_tidak_dihitung_salah_di_uji_lintas_orang(tmp_path):
    akar = tmp_path / "raw"
    for p in ("S01", "S02"):
        rekam_palsu(akar, "sibi", "A", 1, penanda=p)
        rekam_palsu(akar, "sibi", "B", 2, penanda=p)
    rekam_palsu(akar, "sibi", "K001", 3, penanda="S01")  # kata baru: baru direkam S01
    uji = model.evaluasi(dataset.baca_semua("sibi", akar), "sibi")
    assert uji["jenis_uji"] == "lintas orang"
    assert uji["akurasi"] > 0.95 and uji["belum_teruji"] == []
    assert uji["lintas_sesi_untuk"] == ["K001"] and uji["per_label"]["K001"] > 0.95


def test_orang_baru_hanya_merekam_kata_baru_tetap_teruji(tmp_path):
    """Skenario nyata: S01 merekam huruf, S02 hanya merekam kata baru -> lintas sesi, bukan 'belum teruji'."""
    akar = tmp_path / "raw"
    rekam_palsu(akar, "sibi", "A", 1)
    rekam_palsu(akar, "sibi", "B", 2)
    rekam_palsu(akar, "sibi", "K001", 3, penanda="S02")
    uji = model.evaluasi(dataset.baca_semua("sibi", akar), "sibi")
    assert uji["akurasi"] > 0.95 and "lintas sesi" in uji["jenis_uji"] and uji["belum_teruji"] == []


# ---------- cadangan model ----------

def test_model_lama_dicadangkan_dan_bisa_dipulihkan(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "CADANGAN_MODEL_MAKS", 2)
    akar = tmp_path / "raw"
    rekam_palsu(akar, "sibi", "A", 1)
    rekam_palsu(akar, "sibi", "B", 2)
    df = dataset.baca_semua("sibi", akar)
    path = tmp_path / "models" / "sibi.joblib"
    for nomor in range(4):
        model.simpan(model.latih(df, "sibi"), "sibi", {"nomor": nomor}, path=path)
    cadangan = model.daftar_cadangan("sibi", path)
    assert len(cadangan) == 2  # yang lebih lama dibuang
    assert model.muat("sibi", cadangan[0])["nomor"] == 2  # cadangan terbaru = model sebelum yang sekarang
    model.pulihkan_cadangan("sibi", cadangan[0], path)
    assert model.muat("sibi", path)["nomor"] == 2


# ---------- suara ----------

def test_satu_suara_gagal_yang_lain_tetap_jalan(tmp_path, monkeypatch):
    (tmp_path / suara.nama_berkas("A")).write_bytes(b"RIFF" + b"\x00" * 100)
    monkeypatch.setattr(suara.sys, "platform", "linux")  # tidak bisa membuat WAV baru
    berhasil, gagal = suara.siapkan(["A", "halo", "A"], folder=tmp_path)
    assert list(berhasil) == ["A"] and gagal == ["halo"]
