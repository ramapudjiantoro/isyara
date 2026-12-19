from isyara.penyaring import Kejadian, Penyaring, Perangkai


def isi(p, data):
    hasil = None
    for label, yakin in data:
        hasil = p.tambah(label, yakin)
    return hasil


def test_butuh_jendela_penuh_dan_mayoritas():
    p = Penyaring(jendela=10, ambang=0.7)
    assert isi(p, [("A", 0.9)] * 9) is None          # baru 9 frame
    assert p.tambah("A", 0.9) == "A"                  # 10 frame, mayoritas A
    p = Penyaring(jendela=10, ambang=0.7)
    assert isi(p, [("A", 0.9)] * 5 + [("B", 0.9)] * 5) is None  # 5-5: belum mayoritas


def test_keyakinan_rendah_tidak_dihitung():
    p = Penyaring(jendela=10, ambang=0.7)
    assert isi(p, [("A", 0.5)] * 10) is None
    assert isi(Penyaring(10, 0.7), [("A", 0.9)] * 6 + [("B", 0.6)] * 4) == "A"


def test_huruf_tidak_berulang_tanpa_jeda():
    r = Perangkai(jeda_min=5)
    keluar = [r.tambah(x) for x in ["A", "A", "A", None, "A", "B", "B"]]
    huruf = [k.teks if k else None for k in keluar]
    assert huruf == ["A", None, None, None, None, "B", None] and r.teks == "AB"


def test_huruf_kembar_setelah_jeda():
    r = Perangkai(jeda_min=5)
    for x in ["L"] + [None] * 5 + ["L"]:
        r.tambah(x)
    assert r.teks == "LL"


def test_spasi_hapus_bersihkan():
    r = Perangkai()
    r.tambah("A"); r.spasi(); r.spasi()
    assert r.teks == "A "
    r.hapus(); assert r.teks == "A"
    r.bersihkan(); assert r.teks == "" and r.tambah("A") == Kejadian("huruf", "A")


def eja(r, label_per_pose, frame_per_pose=12, jeda=6):
    """Tiru tangan: tiap pose ditahan beberapa frame, lalu tangan turun (None) sebentar."""
    hasil = []
    for x in label_per_pose:
        hasil += [r.tambah(x) for _ in range(frame_per_pose)]
        hasil += [r.tambah(None) for _ in range(jeda)]
    return [k for k in hasil if k]


def test_pose_spasi_menutup_kata_dan_membaca_ulang_seluruh_kalimat():
    r = Perangkai()
    kejadian = eja(r, list("HALO") + ["SPASI"] + list("NAMAKU") + ["SPASI"] + list("RAMA") + ["SPASI"])
    assert r.teks == "HALO NAMAKU RAMA "
    assert [k.teks for k in kejadian if k.jenis == "spasi"] == ["HALO", "HALO NAMAKU", "HALO NAMAKU RAMA"]
    assert "SPASI" not in r.teks


def test_spasi_membaca_ulang_isyarat_kata_dan_mengikuti_hapus_bersihkan():
    r = Perangkai(teks_kata={"K001": "TERIMA KASIH"})
    kejadian = eja(r, ["K001"] + list("BUDI") + ["SPASI"])
    assert kejadian[-1] == Kejadian("spasi", "TERIMA KASIH BUDI")
    eja(r, list("XY") + ["HAPUS", "HAPUS"] + list("YA") + ["SPASI"])  # typo dihapus: tidak ikut dibaca
    assert r.spasi() is None and r.teks == "TERIMA KASIH BUDI YA "
    r.bersihkan()
    assert eja(r, list("OK") + ["SPASI"])[-1] == Kejadian("spasi", "OK")  # setelah bersihkan mulai dari awal


def test_spasi_ganda_atau_di_awal_tidak_mengucapkan_apa_pun():
    r = Perangkai()
    assert r.spasi() is None and r.teks == ""  # subtitle kosong
    eja(r, ["A", "SPASI", "SPASI"])
    assert r.teks == "A " and r.spasi() is None


def test_pose_hapus_membetulkan_typo():
    r = Perangkai()
    kejadian = eja(r, list("ISYRA") + ["HAPUS", "HAPUS"] + list("ARA"))
    assert r.teks == "ISYARA"
    assert [k.teks for k in kejadian if k.jenis == "hapus"] == ["A", "R"]


def tahan(r, label, detik, mulai, fps=20):
    """Tiru pose ditahan selama `detik` pada `fps` frame per detik. Kembalikan waktu terakhir."""
    t = mulai
    for i in range(int(detik * fps)):
        t = mulai + i / fps
        r.tambah(label, waktu=t)
    return t


def test_hapus_sebentar_hanya_menghapus_satu():
    r = Perangkai(jeda_min=5)
    for i, x in enumerate("ABCD"):
        r.tambah(x, waktu=i); r.tambah(None, waktu=i)
        for _ in range(5):
            r.tambah(None, waktu=i)
    tahan(r, "HAPUS", 0.9, mulai=10)  # kurang dari HAPUS_ULANG_TUNDA (1 dtk): hanya 1 terhapus
    assert r.teks == "ABC"


def test_hapus_ditahan_terus_menghapus_seperti_backspace():
    from isyara import config
    r = Perangkai()
    for h in "ISYARAKU":
        r.potongan.append(h)
    assert (config.HAPUS_ULANG_TUNDA, config.HAPUS_ULANG_JEDA) == (1.0, 0.5)  # T38: diperlambat 08-12-2026
    # 16 fps (frame tiap 0,0625 dtk, angka pas tanpa pembulatan). Frame 0 .. 2,5625 dtk.
    # Hapus di 0 (langsung), 1,0 (setelah tunda 1 dtk), lalu tiap 0,5: 1,5 / 2,0 / 2,5 = 5 huruf.
    tahan(r, "HAPUS", 2.6, mulai=0, fps=16)
    assert r.teks == "ISY"


def test_hapus_ditahan_berhenti_saat_pose_berganti_dan_aman_saat_kosong():
    r = Perangkai()
    for h in "AB":
        r.potongan.append(h)
    t = tahan(r, "HAPUS", 5, mulai=0)  # ditahan jauh lebih lama dari isi subtitle
    assert r.teks == ""
    r.tambah("C", waktu=t + 0.05)  # pose berganti: huruf baru masuk, hapus berulang berhenti
    tahan(r, "C", 2, mulai=t + 0.1)
    assert r.teks == "C"


def test_frame_ragu_sesaat_tidak_memutus_hapus_berulang():
    r = Perangkai(jeda_min=5)
    r.potongan.extend("ABCDEFGH")
    tahan(r, "HAPUS", 1.2, mulai=0)  # hapus 1 langsung, lalu 1 lagi di 1,0 dtk
    for i in range(3):  # 3 frame tanpa label stabil (< jeda_min): masih dianggap ditahan
        r.tambah(None, waktu=1.25 + i * 0.05)
    tahan(r, "HAPUS", 0.5, mulai=1.4)  # 1,4..1,85: tetap berulang, hapus di 1,5 dtk
    assert r.teks == "ABCDE"


def test_hapus_lalu_huruf_yang_sama_langsung_bisa_masuk():
    # typo "AB" -> hapus B -> isyaratkan B lagi tanpa harus menurunkan tangan
    r = Perangkai()
    for x in ["A", None, None, None, None, None, "B", "HAPUS", "B"]:
        r.tambah(x)
    assert r.teks == "AB"


def test_hapus_bisa_menghapus_spasi_dan_aman_saat_kosong():
    r = Perangkai()
    eja(r, ["A", "SPASI", "HAPUS", "HAPUS", "HAPUS"])
    assert r.teks == ""


def test_penyaring_dan_perangkai_dengan_tebakan_bergoyang():
    """Peralihan antar-pose sering memberi 1-3 frame tebakan acak; tidak boleh ikut masuk."""
    p, r = Penyaring(10, 0.7), Perangkai()
    aliran = []
    for x in ["A", "B", "SPASI", "C", "HAPUS"]:
        aliran += [(x, 0.95)] * 15 + [("Q", 0.9), ("Z", 0.6), (None, 0.0)] + [(None, 0.0)] * 8
    kejadian = [k for k in (r.tambah(p.tambah(l, y)) for l, y in aliran) if k]
    assert r.teks == "AB " and [k.jenis for k in kejadian] == ["huruf", "huruf", "spasi", "huruf", "hapus"]
