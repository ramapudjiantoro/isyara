# Isyara v2.0 (polished + website)

**Coba langsung di browser: https://ramapudjiantoro.github.io/isyara/**

**Isyara** membaca pose tangan dari **webcam**, lalu menampilkannya sebagai **subtitle** dan **suara**.

> **Versi 2.0**: tampilan jendela kamera baru (font, ikon, panel, contekan) + versi **website** yang siap deploy. Saat dipisah (08-12-2026), akurasi, data, dan model sama persis dengan **Isyara v1.0**; sejak itu diperbarui terpisah.

📘 Penjelasan lengkap cara kerja, alasan desain, dan FAQ: **[GUIDELINE.md](GUIDELINE.md)**.

## Cara kerja
```
Webcam → OpenCV (ambil gambar) → MediaPipe (21 titik tangan)
      → normalisasi titik → model scikit-learn (tebak isyarat)
      → saring beberapa frame → subtitle + suara (WAV suara Windows Indonesia, diputar winsound)
```
Analogi web: **frontend** = jendela OpenCV (video + subtitle), **backend** = script Python yang membaca tangan dan menebak isyarat, **"database"** = dataset CSV + file model hasil latih (read-only). Tidak ada server dan tidak butuh internet.

## Versi website (cicilan 1, belum untuk HP)
Model yang sama, berjalan di browser (HTML/CSS/JS biasa di folder `web/`, tanpa server dan tanpa build). Lihat **GUIDELINE A9 dan B16**.
```powershell
cd "C:\Rama Pudjiantoro\ClaudeOS\Isyara\Isyara-v2.0"
& "$HOME\.venvs\isyara\Scripts\python.exe" scripts\ekspor_web.py
& "$HOME\.venvs\isyara\Scripts\python.exe" -m http.server 8765 --bind 127.0.0.1
```
Buka http://localhost:8765/web/. Test paritas JS vs Python: `node --test "web/tests/*.test.mjs"`.

**Siap deploy:** `scripts\bikin_web.py` membuat `%USERPROFILE%\IsyaraRilis\Isyara-web-<versi>.zip` (isinya = akar situs). Unggah ke hosting statis **HTTPS** (GUIDELINE A9 langkah 7).

## Untuk tim: aplikasi bertombol (tanpa PowerShell)
Tim memasang Isyara dari satu file ZIP (ikuti `BACA DULU.txt` di dalamnya): Unblock → Extract All → **Pasang Isyara** → ikon **Isyara** di Desktop. Semua fungsi (mulai, kelola isyarat kata, rekam, latih, cek laptop, pembaruan, laporan masalah) ada di menu. Lihat **GUIDELINE A0, A8, B12–B15**.

Membuat paketnya (Rama):
```powershell
cd "C:\Rama Pudjiantoro\ClaudeOS\Isyara\Isyara-v2.0"
& "$HOME\.venvs\isyara\Scripts\python.exe" paket\bikin_paket.py
```
Hasil di `%USERPROFILE%\IsyaraRilis\`. Menu versi pengembang (data = folder repo): klik dua kali `scripts\menu.pyw`.

## Setup pengembang (Windows, sekali saja)
> **T24:** `mediapipe==0.10.14` sudah tidak tersedia di PyPI untuk Windows, jadi langkah 2 di bawah gagal di laptop baru. Salin library dari cadangan `%USERPROFILE%\.venvs\cadangan-isyara-site-packages-20261206` ke `Lib\site-packages` venv baru.
**1. Install Python 3.11.** Python 3.13 ke atas tidak bisa.
```powershell
winget install -e --id Python.Python.3.11
```
Tutup PowerShell lalu buka lagi. Cek dengan `py -3.11 --version`, harus muncul `Python 3.11.x`.

**2. Buat venv di luar folder project, lalu install library.**
```powershell
cd "C:\Rama Pudjiantoro\ClaudeOS\Isyara\Isyara-v2.0"
py -3.11 -m venv "$HOME\.venvs\isyara"
& "$HOME\.venvs\isyara\Scripts\python.exe" -m pip install --upgrade pip
& "$HOME\.venvs\isyara\Scripts\python.exe" -m pip install -r requirements.txt
```

**3. Verifikasi.** Semua baris harus `[LULUS]`. Saat pertama kali dijalankan, import MediaPipe bisa makan waktu 10–30 detik.
```powershell
cd "C:\Rama Pudjiantoro\ClaudeOS\Isyara\Isyara-v2.0"
& "$HOME\.venvs\isyara\Scripts\python.exe" scripts\cek_setup.py
```
Lalu tes suara (harus terdengar Bahasa Indonesia):
```powershell
cd "C:\Rama Pudjiantoro\ClaudeOS\Isyara\Isyara-v2.0"
& "$HOME\.venvs\isyara\Scripts\python.exe" scripts\cek_suara.py
```
Syarat membuat suara baru: suara **Indonesian** terpasang (Settings → Time & language → Speech → Manage voices → Add voices). Laptop yang hanya **memutar** file di `audio/` tidak butuh syarat ini.

Terakhir, tes kamera visual (tekan `q` untuk keluar):
```powershell
cd "C:\Rama Pudjiantoro\ClaudeOS\Isyara\Isyara-v2.0"
& "$HOME\.venvs\isyara\Scripts\python.exe" scripts\cek_kamera.py
```

## Alur kerja (setelah setup)
| Langkah | Script |
|:---|:---|
| Rekam huruf SIBI A–Z (terpandu) | `scripts\rekam.py --penanda S01` (SPASI = rekam, n/b = pindah huruf, q = keluar) |
| Rekam pose perintah SPASI & HAPUS | `scripts\rekam.py --penanda S01 --huruf SPASI,HAPUS` |
| Lihat jumlah data | `scripts\rekam.py --ringkasan` |
| Cek kualitas data | `scripts\cek_data.py` |
| Latih model + uji akurasi | `scripts\latih.py` (hasil: `models\sibi.joblib`) |
| Jalankan aplikasi | `scripts\jalankan.py` (pose SPASI = spasi + ucapkan kata, pose HAPUS/tos = hapus huruf; tombol SPASI/BACKSPACE/c/s/f, **m = ganti SIBI/BISINDO**, q = keluar) |
| **BISINDO** (1–2 tangan) | tambahkan `--sistem bisindo` ke `rekam.py`, `cek_data.py`, `latih.py` (hasil: `models\bisindo.joblib`). Lihat GUIDELINE A7 |
| Rekam isyarat **kata** | buat katanya di menu (Kelola Isyarat), lalu `scripts\rekam.py --penanda S01 --label K001`. Lihat GUIDELINE A8 |
| Menu bertombol (pengembang) | `scripts\menu.pyw` |

## Struktur
```
scripts/       perintah yang dijalankan (+ menu.pyw = menu bertombol)
src/isyara/    kode inti (config, kamera, fitur, dataset, model, penyaring, suara,
               kosakata, pelatih, launcher, tombol, proses, lingkungan, pembaruan)
paket/         pembuat paket + installer untuk laptop tim (bikin_paket.py, pasang.pyw, mulai.pyw)
aset/          ikon aplikasi
data/raw/      CSV rekaman per sistem: sibi/, bisindo/ (tidak masuk Git)
models/        model hasil latih (tidak masuk Git)
audio/         WAV suara per kata (ikut di-commit)
docs/          daftar kosakata + log eksperimen
tests/         unit test
```
