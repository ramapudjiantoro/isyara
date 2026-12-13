"""Ekspor model yang sudah dilatih ke versi website (web/model/*.json).

Jalankan setiap selesai melatih ulang model, atau setelah fitur.py / config.py berubah:
    python scripts/ekspor_web.py

Analogi web: model .joblib = "database" milik aplikasi laptop (Python). Website tidak bisa
membaca .joblib, jadi isinya disalin ke JSON biasa yang dibaca JavaScript di browser:
- angka penyetara skala (dan PCA untuk BISINDO),
- semua contoh rekaman yang dipakai kNN (sudah ditransformasi),
- teks isyarat kata dan angka-angka penyaring dari config.py.
Juga menulis web/tests/uji_<sistem>.json: contoh landmark mentah + jawaban Python, supaya
test JavaScript (node --test web/tests) bisa membuktikan hasil JS sama dengan Python.
Huruf A-Z yang sudah punya WAV ikut disalin ke web/audio/ (cadangan kalau browser tidak punya
suara bahasa Indonesia).
"""
import base64
import json
import shutil

import _path  # noqa: F401
import numpy as np

from isyara import config, dataset, fitur, kosakata, model, suara

WEB = config.ROOT / "web"
JUMLAH_UJI = 1000  # baris acak per sistem untuk test paritas JS


def daftar(a) -> list:
    return np.asarray(a, dtype=float).round(8).tolist()


def ekspor_model(sistem: str) -> dict:
    paket = model.muat(sistem)
    pipa = paket["model"]
    knn = pipa[-1]
    if knn.weights != "uniform" or knn.effective_metric_ != "euclidean":
        raise SystemExit(f"kNN {sistem} bukan uniform/euclidean; model.js perlu disesuaikan dulu")
    skala = pipa.named_steps["standardscaler"]
    pca = pipa.named_steps.get("pca")
    kelas = [str(c) for c in knn.classes_]
    return {
        "sistem": sistem,
        "versi_fitur": paket["versi_fitur"],
        "dibuat": paket.get("dibuat"),
        "akurasi": paket.get("akurasi"),
        "jenis_uji": paket.get("jenis_uji"),
        "k": int(knn.n_neighbors),
        "kelas": kelas,
        "skala_mean": daftar(skala.mean_),
        "skala_std": daftar(skala.scale_),
        "pca_mean": daftar(pca.mean_) if pca is not None else None,
        "pca_komponen": daftar(pca.components_) if pca is not None else None,
        "dimensi": int(knn._fit_X.shape[1]),
        # Contoh latih kNN: float32 dikemas base64 (±1,3 MB), jauh lebih kecil daripada daftar angka JSON.
        "contoh": base64.b64encode(np.ascontiguousarray(knn._fit_X, dtype="<f4").tobytes()).decode(),
        "contoh_label": [int(i) for i in knn._y],
        "teks_kata": kosakata.peta_teks(sistem),
        # Batas "tangan belum diam" (T37); None = model lama tanpa kalibrasi.
        "batas_gerak": paket.get("batas_gerak"),
    }


def ekspor_uji(sistem: str, pipa) -> dict:
    """Contoh landmark mentah + fitur & tebakan Python ('kunci jawaban' untuk test JS)."""
    df = dataset.baca_semua(sistem)
    df = df.sample(min(JUMLAH_UJI, len(df)), random_state=0)
    tangan = dataset.tangan_per_baris(df, sistem)
    rasio = df["rasio"].fillna(config.RASIO_DATA_LAMA).to_numpy(float) if "rasio" in df \
        else np.full(len(df), config.RASIO_DATA_LAMA)
    sisi = df["tangan"].to_numpy() if "tangan" in df else np.full(len(df), "Right")
    kasus, bentuk_lalu = [], None
    for t, r, s in zip(tangan, rasio, sisi):
        daftar_tangan = [t] if np.ndim(t) == 2 else list(t)
        f = fitur.untuk_sistem(sistem, daftar_tangan, float(r), [s])
        label, yakin = model.tebak(pipa, daftar_tangan, sistem, float(r), [s])
        bentuk = fitur.bentuk_tangan(daftar_tangan, float(r))
        ubah = fitur.perubahan_bentuk(bentuk_lalu, bentuk) if bentuk_lalu else None  # dibanding kasus sebelumnya
        kasus.append({"tangan": [daftar(x) for x in daftar_tangan], "rasio": float(r), "sisi": [str(s)],
                      "fitur": daftar(f), "label": label, "yakin": round(yakin, 6),
                      "ubah_dari_sebelumnya": None if ubah is None or not np.isfinite(ubah) else round(ubah, 6)})
        bentuk_lalu = bentuk
    return {"sistem": sistem, "kasus": kasus}


def salin_suara() -> int:
    tujuan = WEB / "audio"
    tujuan.mkdir(parents=True, exist_ok=True)
    jumlah = 0
    for huruf in dataset.HURUF:
        asal = config.AUDIO / suara.nama_berkas(huruf)
        if asal.is_file():
            shutil.copy2(asal, tujuan / f"{huruf}.wav")
            jumlah += 1
    (tujuan / "kata").mkdir(exist_ok=True)
    for kata in config.KATA_SUARA_BAWAAN:  # kata demo (config): tetap bersuara tanpa suara Indonesia
        asal = config.AUDIO / suara.nama_berkas(kata)
        if asal.is_file():
            shutil.copy2(asal, tujuan / "kata" / f"{kata}.wav")
            jumlah += 1
    return jumlah


def salin_contekan() -> list:
    """aset/contekan/<sistem>.png (dipakai juga jendela laptop) -> web/contekan/."""
    tujuan = WEB / "contekan"
    tujuan.mkdir(parents=True, exist_ok=True)
    hasil = []
    for sistem in dataset.SISTEM:
        asal = config.ROOT / "aset" / "contekan" / f"{sistem}.png"
        if asal.is_file():
            shutil.copy2(asal, tujuan / asal.name)
            hasil.append(sistem)
    return hasil


def main():
    (WEB / "model").mkdir(parents=True, exist_ok=True)
    (WEB / "tests").mkdir(parents=True, exist_ok=True)
    pengaturan = {
        "RASIO_DATA_LAMA": config.RASIO_DATA_LAMA,
        "MAKS_TANGAN": config.MAKS_TANGAN,
        "CONFIDENCE_DETEKSI": config.CONFIDENCE_DETEKSI,
        "JENDELA_SMOOTHING": config.JENDELA_SMOOTHING,
        "AMBANG_CONFIDENCE": config.AMBANG_CONFIDENCE,
        "LABEL_SPASI": config.LABEL_SPASI,
        "LABEL_HAPUS": config.LABEL_HAPUS,
        "HAPUS_ULANG_TUNDA": config.HAPUS_ULANG_TUNDA,
        "HAPUS_ULANG_JEDA": config.HAPUS_ULANG_JEDA,
        "GERAK_JEDA_FRAME": config.GERAK_JEDA_FRAME,
        "KATA_WAV": [k for k in config.KATA_SUARA_BAWAAN if (config.AUDIO / suara.nama_berkas(k)).is_file()],
        "sistem": [],
    }
    for sistem in dataset.SISTEM:
        try:
            data = ekspor_model(sistem)
        except FileNotFoundError:
            print(f"Model {sistem.upper()} belum ada, dilewati.")
            continue
        (WEB / "model" / f"{sistem}.json").write_text(json.dumps(data), encoding="utf-8")
        uji = ekspor_uji(sistem, model.muat(sistem)["model"])
        (WEB / "tests" / f"uji_{sistem}.json").write_text(json.dumps(uji), encoding="utf-8")
        pengaturan["sistem"].append(sistem)
        print(f"{sistem.upper()}: {len(data['contoh_label'])} contoh, {len(data['kelas'])} kelas, "
              f"{len(uji['kasus'])} kasus uji")
    (WEB / "model" / "aturan.json").write_text(json.dumps(pengaturan, indent=1), encoding="utf-8")
    print(f"Suara huruf disalin: {salin_suara()} berkas")
    ada = salin_contekan()
    print(f"Contekan disalin: {', '.join(ada) or '-'}"
          + ("" if len(ada) == len(dataset.SISTEM) else "  (yang belum ada: simpan di aset/contekan/<sistem>.png)"))
    print(f"Selesai -> {WEB}")


if __name__ == "__main__":
    main()
