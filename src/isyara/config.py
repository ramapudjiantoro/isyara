"""Konfigurasi bersama. Ubah di sini, bukan di tiap script."""
import os
from pathlib import Path

# Folder PROGRAM: kode, dokumen, dan data bawaan.
ROOT = Path(__file__).resolve().parents[2]

# Folder DATA: rekaman, model, suara, kosakata, log, pengaturan (semua yang berubah saat dipakai).
# Di laptop pengembang = folder repo ini. Di aplikasi terpasang, launcher mengisi ISYARA_DATA
# (mis. %LOCALAPPDATA%\Isyara), supaya update program tidak pernah menyentuh data pengguna.
DATA = Path(os.environ["ISYARA_DATA"]) if os.environ.get("ISYARA_DATA") else ROOT
DATA_RAW = DATA / "data" / "raw"
DATA_PROCESSED = DATA / "data" / "processed"
MODELS = DATA / "models"
AUDIO = DATA / "audio"
LOG = DATA / "log"

# Naikkan angka ini setiap cara normalisasi di fitur.py berubah.
# Model yang dilatih dengan versi fitur lain tidak boleh dipakai.
VERSI_FITUR = 3  # 3 = 37 angka: sudut jari, jarak ujung jari, tanda silang, arah tangan (fitur.fitur_lengkap)
VERSI_DUA_TANGAN = 2  # BISINDO: 2 x 37 + 29 ciri hubungan dua tangan = 103 (fitur.fitur_dua_tangan)
# Tinggi/lebar frame kamera. Rekaman yang dibuat sebelum 07-12-2026 tidak menyimpan rasio; semuanya
# direkam dengan webcam laptop Rama 640x360 (16:9). Rekaman baru menyimpan rasionya sendiri (kolom 'rasio').
RASIO_DATA_LAMA = 360 / 640

KAMERA_DEFAULT = 0          # 0 = webcam bawaan laptop
# Jumlah tangan yang dibaca per sistem: SIBI satu tangan, BISINDO banyak hurufnya dua tangan.
MAKS_TANGAN = {"sibi": 1, "bisindo": 2}
CONFIDENCE_DETEKSI = 0.6
JENDELA_SMOOTHING = 10      # jumlah frame untuk voting mayoritas
AMBANG_CONFIDENCE = 0.7     # tebakan di bawah ini tidak ditampilkan

# Supaya huruf tidak keluar sebelum pose benar-benar terbentuk (keluhan Rama 08-12-2026, T37):
# frame hanya dihitung kalau tangan DIAM, yaitu bentuk tangan dibanding GERAK_JEDA_FRAME frame sebelumnya
# berubah tidak lebih dari batas_gerak. batas_gerak = persentil PERSENTIL_GERAK perubahan bentuk saat huruf
# memang DITAHAN di rekaman; dihitung otomatis saat melatih (model.kalibrasi) dan disimpan di file model.
GERAK_JEDA_FRAME = 5
PERSENTIL_GERAK = 98

# Pose PERINTAH (bukan huruf). Direkam dan dilatih seperti huruf (rekam.py --huruf SPASI,HAPUS),
# tapi di aplikasi tidak ditulis sebagai teks, melainkan menjalankan perintah.
LABEL_SPASI = "SPASI"   # pose buatan sendiri: tambah spasi, lalu ucapkan kata yang baru selesai
LABEL_HAPUS = "HAPUS"   # lima jari terbuka seperti tos: hapus huruf terakhir (koreksi typo)
PERINTAH = (LABEL_SPASI, LABEL_HAPUS)
# Pose HAPUS yang DITAHAN menghapus berulang, seperti menahan tombol backspace.
# 08-12-2026 (Rama): 0,6 / 0,25 dtk terlalu cepat, sering terhapus lebih dari yang diinginkan (T38).
HAPUS_ULANG_TUNDA = 1.0   # detik setelah hapus pertama sebelum mulai hapus berulang
HAPUS_ULANG_JEDA = 0.5    # detik antar-hapus saat berulang (2 huruf per detik)

# Isyarat KATA buatan pengguna (CRUD lewat isyara.kosakata): ID tetap K001, K002, ...
# ID dipakai sebagai nama folder dan label model; teks yang tampil disimpan di kosakata.json,
# jadi mengganti teks ("HALO" -> "HALLO") tidak perlu merekam atau melatih ulang.
AWALAN_KATA = "K"
PANJANG_KATA_MAKS = 30
MIN_FRAME_PER_ISYARAT = 50  # di bawah ini isyarat belum boleh ikut dilatih (kurang data)
CADANGAN_MODEL_MAKS = 5     # jumlah cadangan model lama yang disimpan per sistem

# Kata DEMO yang suaranya (WAV) ikut dikemas, supaya tetap terucap di laptop tanpa suara Indonesia
# (08-12-2026, syarat demo 30 detik). Huruf H, A, L, O paling andal di SIBI & BISINDO (98-100% lintas sesi).
KATA_SUARA_BAWAAN = ("halo",)
