"""Latih model, uji akurasinya dengan jujur, lalu (kalau disetujui) simpan.

Dipakai dua pintu yang sama persis: scripts/latih.py (PowerShell) dan tombol "Latih Ulang"
di aplikasi. Latih dan simpan sengaja dipisah: aplikasi menampilkan hasil uji dulu, lalu
pengguna memilih "Pakai model baru" atau "Batal". Model lama selalu dicadangkan (model.simpan).

Urutan kerja:
1. Baca semua rekaman di data/raw/<sistem>/. Isyarat yang datanya terlalu sedikit dilewati.
2. UJI dulu: data dibagi per orang (atau per sesi kalau baru 1 orang); kelompok uji tidak pernah
   ikut dilatih. Hasil: akurasi, isyarat terlemah, isyarat yang tertukar.
3. Latih model final dari SEMUA data.
"""
from datetime import date

from isyara import config, dataset, kosakata, model


class KurangData(ValueError):
    """Data belum cukup untuk melatih. Pesannya bisa langsung ditampilkan ke pengguna."""


def latih(sistem: str, akar=None, catat=print) -> dict:
    """Uji + latih. Belum menyimpan apa pun. Kembalikan dict hasil (lihat kunci di bawah)."""
    sistem = dataset.cek_sistem(sistem)
    akar = akar if akar is not None else config.DATA_RAW
    try:
        df = dataset.baca_semua(sistem, akar)
    except FileNotFoundError:
        raise KurangData(f"Belum ada rekaman {sistem.upper()} sama sekali.") from None

    aktif = set(kosakata.BAWAAN) | set(kosakata.muat(sistem, akar))
    per_label = df.label.value_counts()
    terlalu_sedikit = sorted(l for l, n in per_label.items() if n < config.MIN_FRAME_PER_ISYARAT)
    yatim = sorted(set(per_label.index) - aktif)  # rekaman tanpa catatan kosakata: tetap dipakai
    df = df[~df.label.isin(terlalu_sedikit)]
    if df.label.nunique() < 2:
        raise KurangData("Minimal 2 isyarat yang sudah direkam untuk bisa melatih model.")

    penanda = sorted(df.penanda.unique())
    catat(f"Data {sistem.upper()}: {len(df)} frame, {df.label.nunique()} isyarat, "
          f"{df.sesi.nunique()} sesi, perekam {', '.join(penanda)}")
    if terlalu_sedikit:
        catat(f"Dilewati (rekaman < {config.MIN_FRAME_PER_ISYARAT} frame): {', '.join(terlalu_sedikit)}")
    catat("Menguji akurasi...")
    hasil = model.evaluasi(df, sistem)
    catat("Melatih model final...")
    final = model.latih(df, sistem)
    kalibrasi = model.kalibrasi(df, sistem)  # batas "tangan diam" (T37)
    return {
        "sistem": sistem, "model": final, "uji": hasil, "penanda": penanda, "kalibrasi": kalibrasi,
        "jumlah_frame": int(len(df)), "label": sorted(map(str, final.classes_)),
        "dilewati": terlalu_sedikit, "tanpa_catatan": yatim,
    }


def simpan(hasil: dict, catat=print):
    """Simpan model hasil latih() (model lama dicadangkan) dan catat di docs/04-eksperimen.md."""
    sistem, uji = hasil["sistem"], hasil["uji"]
    path = model.simpan(hasil["model"], sistem, {
        "akurasi": uji["akurasi"], "jenis_uji": uji["jenis_uji"],
        "penanda": hasil["penanda"], "jumlah_frame": hasil["jumlah_frame"],
        **hasil.get("kalibrasi", {}),
    })
    catat(f"Model tersimpan: {path}")
    log = config.DATA / "docs" / "04-eksperimen.md"
    log.parent.mkdir(parents=True, exist_ok=True)
    nama_model = " + ".join(type(langkah).__name__ for _, langkah in hasil["model"].steps) + f" (k={model.K_TETANGGA})"
    tertukar = ", ".join(f"{a}→{b} ({n})" for (a, b), n in uji["tertukar"][:4]) or "-"
    akurasi = f"**{uji['akurasi']:.1%}**" if uji["akurasi"] is not None else "belum teruji"
    with log.open("a", encoding="utf-8") as f:
        f.write(f"| {date.today():%d-%m-%Y} | latih | {model.versi_fitur(sistem)} | "
                f"{len(hasil['label'])} isyarat {sistem.upper()} / {hasil['jumlah_frame']} frame / "
                f"{', '.join(hasil['penanda'])} | {nama_model} | {akurasi} {uji['jenis_uji']} | "
                f"tertukar: {tertukar} |\n")
    return path


def ringkas(hasil: dict, teks_kata: dict | None = None) -> list:
    """Hasil uji dalam kalimat sederhana (untuk layar aplikasi dan PowerShell)."""
    teks_kata = teks_kata or {}
    nama = lambda i: teks_kata.get(i, i)  # noqa: E731  ID kata -> teks, mis. K001 -> HALO
    uji = hasil["uji"]
    baris = []
    if uji["akurasi"] is None:
        baris.append("Akurasi belum bisa diuji (data masih terlalu sedikit).")
    else:
        baris.append(f"Akurasi: {uji['akurasi']:.1%} ({uji['jenis_uji']}).")
    lemah = sorted(uji["per_label"].items(), key=lambda a: a[1])[:5]
    if lemah:
        baris.append("Paling lemah: " + ", ".join(f"{nama(l)} {a:.0%}" for l, a in lemah))
    if uji["tertukar"]:
        baris.append("Sering tertukar: " + ", ".join(f"{nama(a)}->{nama(b)} ({n})" for (a, b), n in uji["tertukar"][:5]))
    if uji.get("lintas_sesi_untuk"):
        baris.append("Baru direkam 1 orang, jadi diuji lintas sesi (masih optimis): "
                     + ", ".join(nama(l) for l in uji["lintas_sesi_untuk"]))
    if uji.get("belum_teruji"):
        baris.append("Belum bisa diuji (rekaman kurang beragam, mis. baru 1 sesi): "
                     + ", ".join(nama(l) for l in uji["belum_teruji"]))
    if hasil["dilewati"]:
        baris.append(f"Tidak ikut dilatih (rekaman kurang dari {config.MIN_FRAME_PER_ISYARAT} frame): "
                     + ", ".join(nama(l) for l in hasil["dilewati"]))
    return baris


def peringatan(hasil: dict, ambang: float = 0.8) -> list:
    """Isyarat dengan akurasi < ambang: tanda posenya terlalu mirip isyarat lain."""
    return sorted(l for l, a in hasil["uji"]["per_label"].items() if a < ambang)
