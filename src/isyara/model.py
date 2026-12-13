"""Model pengenal isyarat: siapkan data, latih, uji jujur, simpan, muat, tebak.

Model: penyetara skala (StandardScaler) + kNN (k=9).
- Penyetara skala: setiap ciri dibuat berskala sama, supaya ciri kecil seperti
  tanda silang jari R tidak "kalah suara" oleh ciri lain.
- kNN: mencari 9 contoh rekaman yang paling mirip, lalu memilih label terbanyak.
  Keyakinan = porsi tetangga yang setuju (mis. 8 dari 9 = 89%).
- BISINDO saja: PCA di antara keduanya, memadatkan 177 angka menjadi 40 angka inti.
  Tanpa PCA, kNN butuh ±12 ms per frame (fps turun); dengan PCA ±4 ms, akurasi tidak turun.
"""
from collections import Counter
from datetime import datetime
from pathlib import Path

import numpy as np

from isyara import config, dataset, fitur

K_TETANGGA = 9
PCA_BISINDO = 40  # jumlah angka inti setelah dipadatkan (BISINDO)


def siapkan_X(df, sistem: str = "sibi") -> np.ndarray:
    """DataFrame rekaman (angka mentah) -> matriks fitur (SIBI 37, BISINDO 103 per baris)."""
    rasio = df["rasio"].fillna(config.RASIO_DATA_LAMA).to_numpy(float) if "rasio" in df \
        else np.full(len(df), config.RASIO_DATA_LAMA)
    sisi = df["tangan"].to_numpy() if "tangan" in df else np.full(len(df), "Right")
    return np.stack([fitur.untuk_sistem(sistem, t, r, [s])
                     for t, r, s in zip(dataset.tangan_per_baris(df, sistem), rasio, sisi)])


def jumlah_tangan(df) -> np.ndarray:
    """Jumlah tangan per baris rekaman (1 atau 2)."""
    if "tangan_2" not in df:
        return np.ones(len(df), dtype=int)
    return 1 + df["tangan_2"].notna().to_numpy(int)


def buat_model(sistem: str = "sibi"):
    from sklearn.decomposition import PCA
    from sklearn.neighbors import KNeighborsClassifier
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler

    if sistem == "bisindo":
        return make_pipeline(StandardScaler(), PCA(PCA_BISINDO, random_state=0), KNeighborsClassifier(K_TETANGGA))
    return make_pipeline(StandardScaler(), KNeighborsClassifier(K_TETANGGA))


def _uji_per_kelompok(X, y, grup, sistem: str, dihitung=None) -> dict:
    """Leave-one-group-out: setiap kelompok diuji oleh model yang dilatih TANPA kelompok itu.
    dihitung: mask baris yang skornya dihitung (default semua)."""
    dihitung = np.ones(len(y), bool) if dihitung is None else dihitung
    benar, total, salah = 0, 0, Counter()
    per_label = {l: [0, 0] for l in np.unique(y[dihitung])}
    for g in np.unique(grup):
        latih_ = grup != g
        if len(np.unique(y[latih_])) < 2:
            continue  # sisa data terlalu sedikit untuk melatih model pembanding
        # Isyarat yang hanya ada di kelompok uji tidak bisa diuji: model pembanding belum pernah melihatnya.
        uji = (grup == g) & dihitung & np.isin(y, y[latih_])
        if not uji.any():
            continue
        tebak = buat_model(sistem).fit(X[latih_], y[latih_]).predict(X[uji])
        benar += int((tebak == y[uji]).sum())
        total += int(uji.sum())
        salah.update(zip(y[uji][tebak != y[uji]], tebak[tebak != y[uji]]))
        for asli, t in zip(y[uji], tebak):
            per_label[asli][0] += int(asli == t)
            per_label[asli][1] += 1
    return {"benar": benar, "total": total, "salah": salah, "per_label": per_label}


def evaluasi(df, sistem: str = "sibi") -> dict:
    """Uji jujur: data dibagi per KELOMPOK, kelompok uji tidak pernah ikut dilatih.

    - Isyarat yang direkam >= 2 orang: kelompok = orang (akurasi pada orang baru).
    - Kalau belum ada isyarat yang direkam 2 orang: kelompok = nomor sesi (001/002/003). Angka masih optimis.
    - Campuran (mis. huruf sudah 2 orang, kata baru baru 1 orang): akurasi utama tetap lintas orang;
      isyarat yang baru 1 orang diuji lintas sesi dan dicatat di 'lintas_sesi_untuk'.
    """
    X, y = siapkan_X(df, sistem), df.label.to_numpy()
    sesi = np.array([s.split("_")[-1] for s in df.sesi])
    orang = df.penanda.to_numpy()
    jumlah_orang = df.groupby("label").penanda.nunique()
    banyak = set(jumlah_orang[jumlah_orang >= 2].index)
    lintas_sesi_untuk = []
    if len(banyak) >= 2:
        utama = _uji_per_kelompok(X, y, orang, sistem, np.isin(y, list(banyak)))
        jenis = "lintas orang"
        sisa = sorted(set(y) - banyak)
        if sisa:
            tambahan = _uji_per_kelompok(X, y, sesi, sistem, np.isin(y, sisa))
            utama["per_label"].update(tambahan["per_label"])
            utama["salah"].update(tambahan["salah"])
            lintas_sesi_untuk = [l for l in sisa if tambahan["per_label"].get(l, [0, 0])[1]]
    else:
        utama = _uji_per_kelompok(X, y, sesi, sistem)
        jenis = "lintas sesi (1 orang, masih optimis)" if df.penanda.nunique() < 2 else             "lintas sesi (belum ada isyarat yang direkam 2 orang, masih optimis)"
    per_label = utama["per_label"]
    return {
        "akurasi": utama["benar"] / utama["total"] if utama["total"] else None,
        "jenis_uji": jenis,
        "tertukar": utama["salah"].most_common(10),
        "per_label": {l: b / n for l, (b, n) in per_label.items() if n},
        "belum_teruji": sorted(l for l, (_, n) in per_label.items() if not n),
        "lintas_sesi_untuk": lintas_sesi_untuk,
    }


def kalibrasi(df, sistem: str) -> dict:
    """Batas "tangan diam", dihitung dari rekaman itu sendiri (T37, 08-12-2026).

    Saat merekam, setiap huruf DITAHAN. Perubahan bentuk tangan dalam GERAK_JEDA_FRAME frame selama
    ditahan diukur, lalu diambil persentil PERSENTIL_GERAK. Saat aplikasi jalan, perubahan yang lebih
    besar dari batas ini berarti tangan masih bergerak (pose belum jadi / sedang berganti huruf).
    """
    rasio = df["rasio"].fillna(config.RASIO_DATA_LAMA).to_numpy(float) if "rasio" in df         else np.full(len(df), config.RASIO_DATA_LAMA)
    bentuk = [fitur.bentuk_tangan(t, r) for t, r in zip(dataset.tangan_per_baris(df, sistem), rasio)]
    sesi, j = df["sesi"].to_numpy(), config.GERAK_JEDA_FRAME
    gerak = np.array([fitur.perubahan_bentuk(bentuk[i - j], bentuk[i])
                      for i in range(j, len(bentuk)) if sesi[i] == sesi[i - j]])
    gerak = gerak[np.isfinite(gerak)]
    return {"batas_gerak": float(np.percentile(gerak, config.PERSENTIL_GERAK)) if len(gerak) else None}


def latih(df, sistem: str = "sibi"):
    """Latih model final dari SEMUA data (setelah dievaluasi)."""
    return buat_model(sistem).fit(siapkan_X(df, sistem), df.label.to_numpy())


def path_model(sistem: str) -> Path:
    return config.MODELS / f"{dataset.cek_sistem(sistem)}.joblib"


def versi_fitur(sistem: str) -> str:
    """Versi fitur yang dipakai sistem ini, mis. '2' (SIBI) atau '2+2t1' (BISINDO)."""
    if dataset.cek_sistem(sistem) == "bisindo":
        return f"{config.VERSI_FITUR}+2t{config.VERSI_DUA_TANGAN}"
    return str(config.VERSI_FITUR)


def simpan(model, sistem: str, info: dict, path: Path | None = None) -> Path:
    """Simpan model. Model lama (kalau ada) dicadangkan dulu ke models/cadangan/."""
    import joblib

    path = path or path_model(sistem)
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.is_file():
        cadangkan(path, sistem)
    sementara = path.with_suffix(".tmp")
    joblib.dump({"model": model, "sistem": sistem, "versi_fitur": versi_fitur(sistem),
                 "dibuat": datetime.now().isoformat(timespec="seconds"), **info}, sementara)
    sementara.replace(path)  # model lama tidak pernah tertimpa setengah jadi
    return path


def folder_cadangan(path: Path) -> Path:
    return path.parent / "cadangan"


def cadangkan(path: Path, sistem: str) -> Path:
    """Salin model ke models/cadangan/<sistem>_<waktu>.joblib. Simpan maksimal CADANGAN_MODEL_MAKS."""
    import shutil

    folder = folder_cadangan(path)
    folder.mkdir(parents=True, exist_ok=True)
    tujuan = folder / f"{sistem}_{datetime.now():%Y%m%d_%H%M%S_%f}.joblib"
    shutil.copy2(path, tujuan)
    for lama in sorted(folder.glob(f"{sistem}_*.joblib"))[:-config.CADANGAN_MODEL_MAKS]:
        lama.unlink()
    return tujuan


def daftar_cadangan(sistem: str, path: Path | None = None) -> list:
    """Cadangan model sistem ini, terbaru dulu."""
    folder = folder_cadangan(path or path_model(sistem))
    return sorted(folder.glob(f"{dataset.cek_sistem(sistem)}_*.joblib"), reverse=True)


def pulihkan_cadangan(sistem: str, cadangan: Path, path: Path | None = None) -> Path:
    """Pakai lagi model dari cadangan. Model yang sedang dipakai ikut dicadangkan dulu."""
    import shutil

    path = path or path_model(sistem)
    muat(sistem, cadangan)  # pastikan cadangan masih cocok dengan kode sekarang
    if path.is_file():
        cadangkan(path, sistem)
    shutil.copy2(cadangan, path)
    return path


def muat(sistem: str, path: Path | None = None) -> dict:
    """Muat model. Ditolak kalau dibuat dengan versi fitur yang berbeda."""
    import joblib

    paket = joblib.load(path or path_model(sistem))
    if str(paket["versi_fitur"]) != versi_fitur(sistem):
        raise RuntimeError(
            f"Model dibuat dengan versi fitur {paket['versi_fitur']}, kode sekarang versi "
            f"{versi_fitur(sistem)}. Latih ulang: python scripts/latih.py --sistem {sistem}"
        )
    return paket


def tebak(model, tangan, sistem: str = "sibi", rasio: float | None = None, sisi: list | None = None) -> tuple:
    """Satu tangan (21, 3), atau daftar 1-2 tangan untuk BISINDO -> (label, keyakinan 0..1)."""
    daftar = [tangan] if np.ndim(tangan) == 2 else list(tangan)
    peluang = model.predict_proba(fitur.untuk_sistem(sistem, daftar, rasio, sisi)[None, :])[0]
    i = int(np.argmax(peluang))
    return str(model.classes_[i]), float(peluang[i])
