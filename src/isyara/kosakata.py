"""Kosakata: daftar isyarat yang dikenali, plus CRUD isyarat KATA buatan pengguna.

Tiga jenis isyarat:
- huruf    : A-Z (bawaan, tidak bisa dihapus atau diganti teksnya).
- perintah : SPASI dan HAPUS (bawaan).
- kata     : buatan pengguna, mis. HALO. Diberi ID tetap K001, K002, ...

Kenapa kata memakai ID, bukan teksnya langsung?
ID dipakai sebagai nama folder rekaman dan label di model. Teks yang tampil disimpan
terpisah di data/raw/<sistem>/kosakata.json. Jadi mengganti "HALO" menjadi "HALLO"
cukup mengubah satu baris JSON: tidak perlu merekam ulang atau melatih ulang.

Hapus tidak benar-benar menghapus: folder rekaman dipindah ke data/sampah/ dan bisa dipulihkan.
Rekam ulang memindahkan rekaman lama ke data/arsip/ (juga tidak dihapus).
"""
import json
import re
import shutil
from datetime import datetime
from pathlib import Path

from isyara import config, dataset

HURUF = dataset.HURUF
BAWAAN = list(HURUF) + list(config.PERINTAH)


def jenis(id_isyarat: str) -> str:
    """'huruf', 'perintah', atau 'kata'."""
    if id_isyarat in HURUF:
        return "huruf"
    if id_isyarat in config.PERINTAH:
        return "perintah"
    return "kata"


# ---------- penyimpanan ----------

def _akar(akar) -> Path:
    return Path(akar) if akar is not None else config.DATA_RAW


def path_kosakata(sistem: str, akar=None) -> Path:
    return _akar(akar) / dataset.cek_sistem(sistem) / "kosakata.json"


def folder_sampah(sistem: str, akar=None) -> Path:
    return _akar(akar).parent / "sampah" / dataset.cek_sistem(sistem)


def folder_arsip(sistem: str, akar=None) -> Path:
    return _akar(akar).parent / "arsip" / dataset.cek_sistem(sistem)


def muat(sistem: str, akar=None) -> dict:
    """{id: {"teks": ..., "dibuat": ...}} untuk semua KATA sistem ini (huruf/perintah tidak dicatat)."""
    path = path_kosakata(sistem, akar)
    if not path.is_file():
        return {}
    return json.loads(path.read_text(encoding="utf-8")).get("kata", {})


def _simpan(sistem: str, kata: dict, akar=None) -> None:
    path = path_kosakata(sistem, akar)
    path.parent.mkdir(parents=True, exist_ok=True)
    sementara = path.with_suffix(".tmp")
    isi = {"keterangan": "ID isyarat kata -> teks yang tampil. Diatur lewat aplikasi Isyara (Kelola Isyarat).",
           "kata": dict(sorted(kata.items()))}
    sementara.write_text(json.dumps(isi, ensure_ascii=False, indent=2), encoding="utf-8")
    sementara.replace(path)  # ditulis utuh sekaligus: file tidak pernah setengah jadi


def teks(sistem: str, id_isyarat: str, akar=None, kamus: dict | None = None) -> str:
    """Teks yang tampil di subtitle untuk sebuah ID. Huruf/perintah = ID-nya sendiri."""
    if jenis(id_isyarat) != "kata":
        return id_isyarat
    kamus = muat(sistem, akar) if kamus is None else kamus
    return kamus.get(id_isyarat, {}).get("teks", id_isyarat)


def peta_teks(sistem: str, akar=None) -> dict:
    """{id: teks} untuk semua kata. Dipakai aplikasi supaya tidak membaca file tiap frame."""
    return {i: v["teks"] for i, v in muat(sistem, akar).items()}


# ---------- validasi ----------

def rapikan_teks(teks_baru: str) -> str:
    """'  halo   dunia ' -> 'HALO DUNIA'."""
    return re.sub(r"\s+", " ", str(teks_baru)).strip().upper()


def cek_teks(sistem: str, teks_baru: str, akar=None, kecuali: str | None = None) -> str:
    """Rapikan lalu periksa teks kata baru. ValueError berisi pesan yang bisa langsung ditampilkan."""
    t = rapikan_teks(teks_baru)
    if not t:
        raise ValueError("Teks isyarat tidak boleh kosong.")
    if len(t) > config.PANJANG_KATA_MAKS:
        raise ValueError(f"Teks terlalu panjang (maksimal {config.PANJANG_KATA_MAKS} huruf).")
    if not re.fullmatch(r"[A-Z0-9][A-Z0-9 \-']*", t):
        raise ValueError("Teks hanya boleh berisi huruf, angka, spasi, tanda - atau '.")
    if t in BAWAAN:
        raise ValueError(f"'{t}' sudah dipakai sebagai huruf/perintah bawaan. Pakai teks lain.")
    for i, v in muat(sistem, akar).items():
        if i != kecuali and v["teks"] == t:
            raise ValueError(f"Kata '{t}' sudah ada di {sistem.upper()}.")
    return t


def id_berikutnya(sistem: str, akar=None) -> str:
    """K001, K002, ... ID tidak pernah dipakai ulang (termasuk yang ada di sampah)."""
    dipakai = set(muat(sistem, akar)) | {p.name for p in (_akar(akar) / sistem).glob("*") if p.is_dir()}
    sampah = folder_sampah(sistem, akar)
    if sampah.is_dir():
        dipakai |= {p.name.split("__")[0] for p in sampah.iterdir()}
    nomor = [int(i[1:]) for i in dipakai if re.fullmatch(rf"{config.AWALAN_KATA}\d+", i)]
    return f"{config.AWALAN_KATA}{max(nomor, default=0) + 1:03d}"


# ---------- CRUD ----------

def tambah(sistem: str, teks_baru: str, akar=None) -> str:
    """Daftarkan kata baru. Kembalikan ID-nya. Rekamannya dibuat lewat rekam.py --label <ID>."""
    t = cek_teks(sistem, teks_baru, akar)
    kata = muat(sistem, akar)
    id_baru = id_berikutnya(sistem, akar)
    kata[id_baru] = {"teks": t, "dibuat": datetime.now().isoformat(timespec="seconds")}
    _simpan(sistem, kata, akar)
    return id_baru


def ubah_teks(sistem: str, id_isyarat: str, teks_baru: str, akar=None) -> str:
    """Ganti teks sebuah kata. Langsung berlaku, tanpa rekam ulang dan tanpa latih ulang."""
    if jenis(id_isyarat) != "kata":
        raise ValueError(f"'{id_isyarat}' adalah {jenis(id_isyarat)} bawaan; teksnya tidak bisa diubah.")
    kata = muat(sistem, akar)
    if id_isyarat not in kata:
        raise ValueError(f"Kata {id_isyarat} tidak ditemukan.")
    kata[id_isyarat]["teks"] = cek_teks(sistem, teks_baru, akar, kecuali=id_isyarat)
    _simpan(sistem, kata, akar)
    return kata[id_isyarat]["teks"]


def _cap_waktu() -> str:
    return datetime.now().strftime("%Y%m%d_%H%M%S")


def hapus(sistem: str, id_isyarat: str, akar=None) -> Path:
    """Pindahkan kata (catatan + rekamannya) ke sampah. Model perlu dilatih ulang sesudahnya."""
    if jenis(id_isyarat) != "kata":
        raise ValueError(f"'{id_isyarat}' adalah {jenis(id_isyarat)} bawaan dan tidak bisa dihapus. "
                         "Kalau rekamannya jelek, pakai Rekam Ulang.")
    kata = muat(sistem, akar)
    if id_isyarat not in kata:
        raise ValueError(f"Kata {id_isyarat} tidak ditemukan.")
    tujuan = folder_sampah(sistem, akar) / f"{id_isyarat}__{_cap_waktu()}"
    tujuan.mkdir(parents=True)
    rekaman = _akar(akar) / sistem / id_isyarat
    if rekaman.is_dir():
        shutil.move(str(rekaman), str(tujuan / "rekaman"))
    (tujuan / "info.json").write_text(json.dumps({"id": id_isyarat, **kata.pop(id_isyarat)},
                                                 ensure_ascii=False, indent=2), encoding="utf-8")
    _simpan(sistem, kata, akar)
    return tujuan


def daftar_sampah(sistem: str, akar=None) -> list:
    """Kata yang pernah dihapus (terbaru dulu): [{nama, id, teks, dihapus}]."""
    folder = folder_sampah(sistem, akar)
    if not folder.is_dir():
        return []
    hasil = []
    for p in folder.iterdir():
        info = p / "info.json"
        if not info.is_file():
            continue
        data = json.loads(info.read_text(encoding="utf-8"))
        cap = p.name.split("__")[-1]
        hasil.append({"nama": p.name, "id": data["id"], "teks": data["teks"],
                      "dihapus": datetime.strptime(cap, "%Y%m%d_%H%M%S").strftime("%d-%m-%Y %H:%M")})
    return sorted(hasil, key=lambda x: x["nama"].split("__")[-1], reverse=True)


def pulihkan(sistem: str, nama_sampah: str, akar=None) -> str:
    """Kembalikan kata dari sampah (ID sama). Kalau teksnya sudah dipakai kata lain: ValueError."""
    asal = folder_sampah(sistem, akar) / nama_sampah
    data = json.loads((asal / "info.json").read_text(encoding="utf-8"))
    id_isyarat = data.pop("id")
    kata = muat(sistem, akar)
    if id_isyarat in kata:
        raise ValueError(f"Kata {id_isyarat} sudah aktif.")
    data["teks"] = cek_teks(sistem, data["teks"], akar)
    tujuan = _akar(akar) / sistem / id_isyarat
    if (asal / "rekaman").is_dir():
        if tujuan.exists():
            raise ValueError(f"Folder rekaman {tujuan} sudah ada.")
        shutil.move(str(asal / "rekaman"), str(tujuan))
    kata[id_isyarat] = data
    _simpan(sistem, kata, akar)
    shutil.rmtree(asal)
    return id_isyarat


def file_rekaman(sistem: str, id_isyarat: str, akar=None) -> list:
    """Nama file CSV rekaman sebuah isyarat saat ini."""
    asal = _akar(akar) / dataset.cek_sistem(sistem) / dataset.cek_label(id_isyarat)
    return sorted(p.name for p in asal.glob("*.csv")) if asal.is_dir() else []


def arsipkan_rekaman(sistem: str, id_isyarat: str, akar=None, hanya=None) -> int:
    """Pindahkan rekaman sebuah isyarat ke arsip (untuk Rekam Ulang). Kembalikan jumlah file.

    hanya: daftar nama file yang dipindah. Rekam Ulang memakai ini supaya data LAMA baru diarsipkan
    SETELAH rekaman baru berhasil, jadi isyarat tidak pernah kehilangan semua datanya kalau perekaman batal.
    """
    asal = _akar(akar) / dataset.cek_sistem(sistem) / dataset.cek_label(id_isyarat)
    files = sorted(asal.glob("*.csv")) if asal.is_dir() else []
    if hanya is not None:
        files = [f for f in files if f.name in set(hanya)]
    if not files:
        return 0
    tujuan = folder_arsip(sistem, akar) / id_isyarat / _cap_waktu()
    tujuan.mkdir(parents=True)
    for f in files:
        shutil.move(str(f), str(tujuan / f.name))
    return len(files)


# ---------- ringkasan untuk layar Kelola Isyarat ----------

def daftar(sistem: str, akar=None, kelas_model=()) -> list:
    """Semua isyarat sistem ini, urut: huruf, perintah, lalu kata.

    Per isyarat: id, teks, jenis, frame (jumlah frame rekaman), penanda (daftar perekam),
    sesi (jumlah file rekaman), di_model (sudah dikenali model yang tersimpan sekarang).
    """
    sistem = dataset.cek_sistem(sistem)
    kata = muat(sistem, akar)
    jumlah = dataset.ringkasan(sistem, _akar(akar))
    sesi = {}
    for p in (_akar(akar) / sistem).glob("*/*.csv"):
        sesi[p.parent.name] = sesi.get(p.parent.name, 0) + 1
    kelas_model = set(map(str, kelas_model))
    urutan = list(HURUF) + list(config.PERINTAH) + sorted(kata)
    urutan += sorted(i for i in jumlah if i not in urutan)  # folder tanpa catatan (mis. salin manual)
    hasil = []
    for i in urutan:
        per_orang = jumlah.get(i, {})
        hasil.append({
            "id": i, "teks": kata.get(i, {}).get("teks", i), "jenis": jenis(i),
            "frame": sum(per_orang.values()), "penanda": sorted(per_orang), "sesi": sesi.get(i, 0),
            "di_model": i in kelas_model,
        })
    return hasil
