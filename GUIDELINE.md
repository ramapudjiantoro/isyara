# GUIDELINE Isyara v2.0

> **Versi 2.0 = versi polished:** semua isi v1.0 ditambah tampilan jendela kamera baru (font, ikon, panel bawah, contekan; A6, B10 langkah 6) dan **versi website siap deploy** (A9, B16). Saat dipisah (08-12-2026), akurasi, data, dan model **sama persis** dengan **Isyara v1.0**; sejak itu keduanya diperbarui terpisah.

Panduan untuk pengguna dan tim. Isinya dibagi empat:
- **Bagian A:** cara memakai Isyara, langkah demi langkah. **A0** = aplikasi bertombol untuk tim (tanpa PowerShell). A1–A8 = cara pengembang lewat PowerShell.
- **Bagian B:** cara kerja di balik layar, langkah demi langkah dengan potongan kode asli.
- **Bagian C:** alasan desain dan batasannya.
- **Bagian D:** FAQ dan kamus istilah.

> **Scope:** mengenali **26 huruf abjad SIBI** (satu tangan) dan **26 huruf abjad BISINDO** (satu atau dua tangan). Di aplikasi, tombol **m** berpindah SIBI ↔ BISINDO.
>
> **Status (03-12-2026):** semua bagian MVP SIBI sudah **✅** jalan dan teruji: rekam, cek data, latih (99,2% lintas sesi, 1 orang), dan aplikasi dengan subtitle serta suara. **BISINDO ✅:** kode dua tangan selesai dan lulus uji otomatis serta simulasi ujung-ke-ujung, dan model 26 huruf + SPASI + HAPUS sudah dilatih (03-12-2026: **98,4%** lintas sesi, 1 orang, 8.900 frame). Uji live 03-12-2026 oleh perekamnya sendiri lancar. Screenshot menunjukkan 18 fps saat tidak ada tangan di layar; fps saat dua tangan terlihat belum dicatat. Akurasi pada orang baru menunggu data dari beberapa orang. Setiap potongan kode di dokumen ini dicek otomatis supaya selalu sama dengan file aslinya (`tests/test_guideline.py`).
>
> **Akurasi & HAPUS (07-12-2026) ✅:** fitur versi 3 membuat pengenalan tahan tangan miring dan kamera 4:3 (uji keras SIBI saat tangan miring 84% → 99,4%, B6b–B6c). Pose HAPUS yang ditahan menghapus terus seperti backspace (A6, B10). Model SIBI dan BISINDO dilatih ulang. Paket ZIP 1.0.0 masih berisi model lama; buat ulang saat delivery.
>
> **Tampilan baru & website (08-12-2026):** jendela kamera dirombak: video tampil utuh, subtitle dan tombol **ikon** pindah ke panel di bawah video, font Plus Jakarta Sans, dan tombol **Contekan** (gambar abjad mode aktif) ✅ (A6, B10). **Versi website** cicilan 1 jalan di browser tanpa server (A9, B16). Perhitungan web sama persis dengan aplikasi laptop (1000/1000) ✅. Pembaca tangan versi browser vs Python pada tangan asli, kamera asli, dan HP **belum diuji** 🔧.
>
> **Delivery (06-12-2026) ✅:** Isyara dikemas menjadi aplikasi bertombol yang dipasang dari satu file ZIP: tanpa PowerShell, tanpa memasang Python, tanpa internet, dan tanpa hak admin. Tim bisa **menambah, mengubah, merekam ulang, dan menghapus isyarat kata** sendiri, lalu melatih ulang model lewat tombol (A0, A8, B12–B15). Diuji di laptop Rama dengan Smart App Control Windows 11 menyala: ZIP bertanda unduhan internet → Unblock → Extract All (9 detik) → Pasang (44 detik) → ikon Desktop membuka Isyara.

**Isyara dalam satu kalimat:** aplikasi laptop yang melihat bentuk tangan lewat webcam, mengenali isyarat yang diperagakan, lalu menampilkannya sebagai teks (subtitle) dan mengucapkannya dengan suara Bahasa Indonesia. Semua berjalan di laptop itu sendiri, tanpa internet dan tanpa server.

---

# BAGIAN A — CARA MEMAKAI (langkah demi langkah)

## A0. Aplikasi Isyara untuk tim (cukup klik tombol) ✅
Ini cara yang dipakai tim. Bagian A1–A8 di bawahnya adalah cara pengembang lewat PowerShell; hasilnya sama, karena tombol-tombol aplikasi menjalankan kode yang sama.

**Memasang (sekali, ±3 menit):** ikuti file `BACA DULU.txt` di dalam ZIP.
1. Klik kanan `Isyara-<versi>.zip` → Properties → centang **Unblock** → OK. *(Wajib, lihat B15 dan T25.)*
2. Klik kanan ZIP → **Extract All**.
3. Buka folder hasil ekstrak → klik dua kali **Pasang Isyara** → klik **Pasang**.
4. Buka Isyara dari ikon **Isyara** di Desktop.

**Menu utama:**
| Tombol | Fungsi |
|:---|:---|
| **SIBI / BISINDO** | Pilih bahasa isyarat (tombol mati kalau modelnya belum dilatih). |
| **MULAI ISYARA** | Buka jendela kamera (A6). Jendela kamera punya tombol yang bisa diklik: Ganti mode, Spasi, Hapus, Bersihkan, Suara, Contekan, Layar penuh, Keluar. |
| **Kelola Isyarat** | Daftar semua isyarat + tambah/ubah/rekam/hapus kata + latih ulang model (A8). |
| **Cek Laptop** | Memeriksa kamera, model, suara Indonesia, dan ruang penyimpanan, lengkap dengan saran perbaikan. |
| **Pengaturan** | Nomor kamera (dengan tombol Coba), suara nyala, langsung layar penuh. |
| **Panduan** | Membuka `PANDUAN.html` (panduan bergambar warna untuk tim). |
| **Perbarui Aplikasi** | Pasang versi baru dari file ZIP pembaruan (atau dari internet kalau alamatnya diatur), atau kembali ke versi sebelumnya. |
| **Laporan Masalah** | Membuat `Laporan-Isyara-<tanggal>.zip` di Desktop (log + ringkasan data, tanpa rekaman dan tanpa nama) untuk dikirim ke pembuat aplikasi. |

**Dukungan jarak jauh:** pembuat aplikasi bisa membantu lewat **Quick Assist** (bawaan Windows 11), menerima file Laporan Masalah lewat WhatsApp, dan mengirim balik ZIP pembaruan (±9 MB). Data tim tidak tersentuh saat aplikasi diperbarui (B15).

**Untuk pengembang (laptop Rama):** menu yang sama bisa dibuka langsung dari repo dengan klik dua kali `scripts\menu.pyw`, atau:
```powershell
cd "C:\Rama Pudjiantoro\ClaudeOS\Isyara\Isyara-v2.0"
& "$HOME\.venvs\isyara\Scripts\pythonw.exe" scripts\menu.pyw
```
Dalam mode ini data dan model yang dipakai adalah folder repo itu sendiri.

**Demo 30 detik di depan juri** (syarat Rama 08-12-2026: kalau tidak bisa didemokan dalam 30 detik, produk belum matang):
1. *Sebelum juri datang (±2 menit):* colok charger, tutup aplikasi lain yang memakai kamera, **Cek Laptop** semua hijau, **Pengaturan**: suara nyala + langsung layar penuh. **Pemanasan:** MULAI ISYARA sekali, lalu Keluar; menu dibiarkan terbuka.
2. *Di depan juri:* klik **MULAI ISYARA** → jendela kamera tampil **di depan** (dipaksa di atas menu saat frame pertama) → eja **H-A-L-O**, tahan diam ±1 detik per huruf → pose **SPASI**, laptop mengucapkan *"halo"*.
3. *Hasil ukur 08-12-2026* (paket ZIP dipasang lewat installer asli, kamera dan MediaPipe asli): menu tampil 7,0 dtk saat pertama kali setelah dipasang, 1,9 dtk berikutnya; klik MULAI sampai video 3,5–5,9 dtk; 16,8 fps; ganti SIBI ↔ BISINDO 0,1 dtk. Rincian start: import MediaPipe+OpenCV ±1,5 dtk, scikit-learn ±2,2 dtk, buka kamera + frame pertama ±1,8 dtk.
4. *Kata demo HALO:* akurasi lintas sesi per huruf SIBI H/A/L/O 100%, BISINDO 98,4–100%; SPASI 99,3–99,7%. WAV "halo" ikut dikemas (`config.KATA_SUARA_BAWAAN`), jadi kata tetap terucap di laptop tanpa suara Indonesia. Hindari X, V, U, R, J, I/Y untuk demo singkat.

**Demo website 30 detik (v2.0):** buka halaman **sebelum** juri datang, klik **Mulai kamera** dan izinkan kamera sekali (browser mengingatnya). Website tidak memuat apa pun dari luar (MediaPipe, model tangan, dan font ada di `web/vendor/`), jadi bisa dijalankan **tanpa internet** dari laptop: ekstrak `Isyara-web-2.0.4.zip` (hasil `bikin_web.py`) ke sebuah folder, misalnya `C:\IsyaraWeb`, lalu `python -m http.server 8765 --directory "C:\IsyaraWeb"` dan buka http://localhost:8765/. Diukur 08-12-2026: halaman siap 1,1 dtk (dari laptop sendiri). Eja H-A-L-O + SPASI seperti versi laptop; suaranya sama di semua perangkat (B16 langkah 7).

**Membuat paket untuk tim (Rama):**
```powershell
cd "C:\Rama Pudjiantoro\ClaudeOS\Isyara\Isyara-v2.0"
& "$HOME\.venvs\isyara\Scripts\python.exe" paket\bikin_paket.py
```
±5 menit. Hasilnya di `%USERPROFILE%\IsyaraRilis\`: `Isyara-<versi>.zip` (installer lengkap), `Isyara-pembaruan-<versi>.zip` (pembaruan program saja), dan `manifest.json`. Skrip ini sekaligus **memasang paketnya ke folder sementara lewat installer asli lalu menjalankannya**; kalau uji itu gagal, paket tidak dibuat. Versi diatur di `src/isyara/__init__.py`.

## A1. Persiapan sekali saja (laptop baru)
> **Perhatian (T24, 06-12-2026):** `pip install mediapipe==0.10.14` sudah **gagal** di Windows karena versi itu dihapus dari PyPI. Laptop tim **tidak perlu** langkah A1 (pakai installer, A0). Untuk laptop pengembang baru, salin library dari cadangan `%USERPROFILE%\.venvs\cadangan-isyara-site-packages-20261206` ke `Lib\site-packages` venv baru.

1. Pastikan laptop **Windows** dan punya **webcam**.
2. Buka **PowerShell**: tekan tombol Windows, ketik `powershell`, tekan Enter.
3. Pasang Python 3.11:
   ```powershell
   winget install -e --id Python.Python.3.11
   ```
   Tutup PowerShell lalu buka lagi.
4. Masuk ke folder Isyara, buat "ruang kerja Python" (venv), lalu pasang semua library:
   ```powershell
   cd "C:\Rama Pudjiantoro\ClaudeOS\Isyara\Isyara-v2.0"
   py -3.11 -m venv "$HOME\.venvs\isyara"
   & "$HOME\.venvs\isyara\Scripts\python.exe" -m pip install -r requirements.txt
   ```
   *venv = folder khusus berisi Python dan library Isyara, supaya tidak tercampur dengan program lain.*
5. **(Hanya untuk laptop yang membuat suara baru)** Pasang suara Bahasa Indonesia: Settings → Time & language → Speech → Manage voices → Add voices → **Indonesian**.
6. Cek semuanya:
   ```powershell
   cd "C:\Rama Pudjiantoro\ClaudeOS\Isyara\Isyara-v2.0"
   & "$HOME\.venvs\isyara\Scripts\python.exe" scripts\cek_setup.py
   ```
   Harus muncul **`SEMUA LULUS (6/6)`**. Tulisan `W0000 ...` dan `INFO ...` yang ikut muncul itu normal, bukan error.

> Semua perintah di bawah dijalankan dari folder `repo` tadi. Supaya ringkas, `PY` di bawah berarti `& "$HOME\.venvs\isyara\Scripts\python.exe"`.

## A2. Membuka kamera dan melihat titik tangan ✅
1. Jalankan:
   ```powershell
   cd "C:\Rama Pudjiantoro\ClaudeOS\Isyara\Isyara-v2.0"
   & "$HOME\.venvs\isyara\Scripts\python.exe" scripts\cek_kamera.py
   ```
2. Tunggu 2–5 detik. Jendela **"Cek Kamera (q = keluar)"** terbuka dan menampilkan wajahmu seperti di cermin.
3. Angkat satu tangan ke depan kamera. Muncul **21 titik merah yang tersambung garis** di tangan, dan tulisan **"Tangan terdeteksi: 1"** di pojok kiri atas.
4. Tekan **q** (huruf q, saat jendela kamera aktif) untuk menutup.
- **Kamera hitam atau error "tidak bisa dibuka":** tutup Zoom/Meet/WA yang memakai kamera. Kalau laptop punya lebih dari satu kamera, tambahkan `--kamera 1` di akhir perintah.

## A3. Tes suara ✅
```powershell
cd "C:\Rama Pudjiantoro\ClaudeOS\Isyara\Isyara-v2.0"
& "$HOME\.venvs\isyara\Scripts\python.exe" scripts\cek_suara.py
```
Laptop mengucapkan *"Halo, ini Isyara. Suara bahasa Indonesia siap."*

## A4. Merekam data huruf SIBI (mode terpandu) ✅
Program membawamu **huruf demi huruf** dari A sampai Z. Setiap huruf direkam **3 sesi** dengan variasi berbeda, lalu program otomatis pindah ke huruf berikutnya.

**Persiapan (2 menit):**
1. Duduk menghadap laptop dengan **cahaya dari depan** (lampu atau jendela di depanmu, bukan di belakang). Latar sebaiknya polos.
2. Siapkan **gambar abjad SIBI** di HP atau kertas sebagai contekan bentuk huruf.
3. Pakai **tangan yang sama** untuk semua huruf, dan nanti tangan yang sama juga saat demo.
4. Setiap orang punya kode tetap: misalnya **S01** = orang pertama, **S02** = orang kedua. Catat siapa memakai kode apa di catatanmu sendiri. Nama asli tidak boleh masuk program.

**Merekam:**
1. Jalankan (ganti `S01` dengan kode orangnya):
   ```powershell
   cd "C:\Rama Pudjiantoro\ClaudeOS\Isyara\Isyara-v2.0"
   & "$HOME\.venvs\isyara\Scripts\python.exe" scripts\rekam.py --penanda S01
   ```
2. Jendela **"Isyara - Rekam"** terbuka. Di pojok kanan atas ada **huruf besar** yang harus diperagakan (mulai dari **A**). Di kiri atas tertulis: `SIBI | S01 | huruf 1/26 | sesi 0/3`.
3. Bentuk huruf itu dengan tangan, sampai titik-titik merah muncul di tanganmu. Lalu tekan **SPASI**.
4. Ada hitung mundur **3 detik**. Pertahankan bentuk huruf.
5. Muncul tulisan merah **"MEREKAM A: 0/100"**. Angkanya naik setiap frame yang ada tangannya, sekitar 3–5 detik. **Tahan bentuknya**, sambil menggeser dan memutar tangan sedikit.
6. Di angka 100, data tersimpan otomatis dan muncul tulisan hijau **"Tersimpan A: ..."**. Hitungan sesi naik jadi `sesi 1/3`.
7. Baca **petunjuk variasi** di layar, lalu tekan SPASI lagi:
   - **Sesi 1:** jarak normal ±50 cm, tangan di tengah.
   - **Sesi 2:** lebih **dekat** ±30 cm, geser ke kiri-kanan.
   - **Sesi 3:** lebih **jauh** ±80 cm, tangan agak miring.
8. Setelah sesi ke-3, program **otomatis pindah ke huruf B**. Ulangi sampai Z.
9. Untuk **J dan Z** (di SIBI aslinya bergerak), layar mengingatkan: cukup **tahan pose akhirnya**.
10. Tombol lain: **n** = lompat ke huruf berikutnya, **b** = kembali ke huruf sebelumnya, **q** = berhenti. Data yang sudah tersimpan tetap aman.
11. Tidak harus sekali jalan. Untuk melanjutkan atau mengulang huruf tertentu saja, pakai `--huruf`, misalnya `--huruf M-T` atau `--huruf A,E,K`.

**Kalau salah rekam** (misalnya salah bentuk huruf): hapus file sesi itu dari folder `data\raw\sibi\<HURUF>\`. Nama filenya tertulis di layar dan di PowerShell. Lalu rekam ulang dengan `--huruf <HURUF>`.

**Cek kelengkapan data:**
```powershell
cd "C:\Rama Pudjiantoro\ClaudeOS\Isyara\Isyara-v2.0"
& "$HOME\.venvs\isyara\Scripts\python.exe" scripts\rekam.py --ringkasan
```
Muncul jumlah frame per huruf dan per orang, serta daftar huruf yang **belum** direkam.

**Target data:** 26 huruf × 3 sesi × 100 frame per orang, sekitar 30–40 menit per orang. Minimal **3 orang** untuk latihan, ditambah **1 orang lain** khusus untuk ujian akurasi.

## A4c. Merekam pose perintah SPASI dan HAPUS ✅
Selain 26 huruf, ada dua pose **perintah**. Keduanya direkam dan dilatih persis seperti huruf, tapi di aplikasi tidak ditulis ke subtitle:

| Label | Bentuk | Fungsi di aplikasi |
|:---|:---|:---|
| **SPASI** | Pose buatan sendiri (ditentukan Rama) | Menambah spasi, lalu **kata yang baru selesai diucapkan utuh** |
| **HAPUS** | Lima jari terbuka dan renggang, telapak menghadap kamera (seperti tos) | Menghapus huruf terakhir (koreksi typo) |

**Syarat pose SPASI:** harus jelas berbeda dari **semua 26 huruf** dan dari HAPUS. Pakai pose yang sama persis setiap kali, dan semua perekam (S01, S02, ...) memakai pose yang sama.

**HAPUS vs huruf B:** B juga telapak terbuka, tapi jari **rapat** dan jempol **dilipat** ke telapak. Untuk HAPUS, jari harus **renggang** dan jempol **terbuka ke samping**, supaya model bisa membedakannya.

1. Rekam (ganti `S01` dengan kode orangnya):
   ```powershell
   cd "C:\Rama Pudjiantoro\ClaudeOS\Isyara\Isyara-v2.0"
   & "$HOME\.venvs\isyara\Scripts\python.exe" scripts\rekam.py --penanda S01 --huruf SPASI,HAPUS
   ```
2. Caranya sama dengan A4: 3 sesi per pose, masing-masing 100 frame. Di layar tertulis **"Bentuk pose SPASI"** beserta petunjuk bentuknya.
3. `rekam.py --ringkasan` menampilkan baris `Pose perintah: SPASI ada, HAPUS ada`.
4. Jalankan `cek_data.py` (A4b). Kalau muncul *"HAPUS lebih mirip B"* atau *"SPASI lebih mirip ..."*, rekam ulang dengan bentuk yang lebih jelas, atau ganti pose SPASI.
5. Latih ulang (A5). Model sekarang mengenali 26 huruf + 2 pose.

Sebelum kedua pose ini direkam dan dilatih, aplikasi tetap jalan normal. Spasi dan hapus bisa lewat tombol keyboard (A6).

## A4b. Mengecek kualitas data ✅
Setelah merekam, jalankan:
```powershell
cd "C:\Rama Pudjiantoro\ClaudeOS\Isyara\Isyara-v2.0"
& "$HOME\.venvs\isyara\Scripts\python.exe" scripts\cek_data.py
```
Program memeriksa empat hal:
1. **Integritas:** setiap sesi berisi 100 frame dan tidak ada angka kosong.
2. **Tangan:** tangan kiri atau kanan dipakai konsisten.
3. **Sesi mencurigakan:** sesi yang bentuknya lebih mirip huruf **lain** daripada sesi huruf itu sendiri. Ini tanda salah rekam, atau huruf yang memang sulit dibaca kamera. Sesi seperti ini sebaiknya direkam ulang (lihat "Kalau salah rekam" di A4).
4. **Estimasi akurasi awal:** model yang sama dengan `latih.py` dilatih dari sebagian sesi, lalu diuji di sesi lain, bergantian. Kalau data baru dari **1 orang**, angka ini masih **terlalu optimis**. Akurasi sebenarnya diukur ke orang yang tidak ikut direkam.

## A5. Melatih model ✅
1. Pastikan data sudah lengkap dan sudah dicek (A4, A4b).
2. Jalankan:
   ```powershell
   cd "C:\Rama Pudjiantoro\ClaudeOS\Isyara\Isyara-v2.0"
   & "$HOME\.venvs\isyara\Scripts\python.exe" scripts\latih.py
   ```
3. Program bekerja sekitar 10–30 detik, lalu menampilkan:
   - **AKURASI** beserta jenis ujinya. *Lintas orang* = diuji ke orang yang tidak ikut direkam (angka yang jujur). *Lintas sesi* = baru 1 orang, jadi angkanya masih optimis.
   - **Huruf terlemah** dan huruf yang **sering tertukar**, misalnya `X->T (22)` artinya 22 frame X ditebak sebagai T.
4. Model tersimpan di `models\sibi.joblib`, dan hasilnya otomatis dicatat ke `docs\04-eksperimen.md`.
5. **Kapan latih ulang?** Setiap ada data baru (orang baru, huruf direkam ulang), atau kalau muncul pesan *"Model dibuat dengan versi fitur ... Latih ulang"*.

**Hasil per 29-11-2026** (1 orang, 7.800 frame): **99,3%** lintas sesi. Huruf terlemah: X (93%, tertukar dengan T) dan R (94%, tertukar dengan U/V).

## A6. Menjalankan aplikasi Isyara ✅
1. Pastikan model sudah dilatih (A5).
2. Jalankan:
   ```powershell
   cd "C:\Rama Pudjiantoro\ClaudeOS\Isyara\Isyara-v2.0"
   & "$HOME\.venvs\isyara\Scripts\python.exe" scripts\jalankan.py
   ```
3. Saat pertama kali dijalankan, muncul tulisan *"Menyiapkan suara 26 huruf"*. Suara setiap huruf dibuat sekali, sekitar 30 detik. Pada pemakaian berikutnya langsung siap. Baris *"Model SIBI dimuat"* menyebut pose perintah yang dikenali model, misalnya `26 huruf + pose SPASI, HAPUS`.
4. Jendela **"Isyara"** terbuka. Video tampil **utuh**; tidak ada tombol yang menutupinya:
   - **Kiri atas (di atas video):** mode (`SIBI`/`BISINDO`), lalu huruf yang sedang terbaca beserta keyakinannya, misalnya `A 89%`. Hurufnya **hijau toska** kalau keyakinannya ≥70%, abu-abu kalau masih ragu.
   - **Kanan atas:** fps.
   - **Panel bawah (di luar video), satu baris ringkas:** tombol **ikon** (label kecil) di kiri dan kanan, **subtitle di tengah** di antaranya. Kalau subtitle terlalu panjang, yang tampil bagian akhirnya.
   - **Contekan:** klik tombol buku (atau tekan **h**) untuk membuka gambar abjad mode aktif di sisi kanan. Gambar ada di `aset/contekan/sibi.png` dan `bisindo.png`; ganti berkasnya kalau tim memakai acuan lain.
5. Bentuk huruf, lalu **tahan diam sekitar ½–1 detik**. Huruf masuk ke subtitle dan diucapkan. Selama tangan masih bergerak, huruf yang terbaca tampil abu-abu dengan tulisan *tahan diam…* dan belum dihitung (B10 langkah 1b). Jadi huruf tidak keluar duluan saat tangan masih menuju pose.
6. Untuk huruf **kembar** (misalnya "LL"): turunkan tangan sebentar, lalu bentuk hurufnya lagi.
7. **Pose perintah** ✅ (setelah direkam dan dilatih, A4c):
   - **Pose SPASI**, tahan ±½ detik: spasi masuk ke subtitle, lalu **kata yang baru dieja diucapkan utuh**. Contoh: eja H-A-L-O, pose SPASI, laptop mengucapkan *"halo"*. Kata yang belum pernah diucapkan butuh ±1 detik untuk dibuat, tapi video tetap jalan. Kata yang sama berikutnya langsung terdengar.
   - **Pose HAPUS (tos)**: menghapus huruf terakhir. **Kalau ditahan, terus menghapus** seperti menahan tombol backspace: 1 huruf langsung, lalu kalau masih ditahan **1 detik** terus menghapus **2 huruf per detik**, sampai pose diganti atau tangan diturunkan. (Diperlambat 08-12-2026 karena sebelumnya, 0,6 detik lalu 4 huruf per detik, sering menghapus lebih dari yang diinginkan, T38.) Setelah menghapus, huruf pengganti bisa langsung diisyaratkan.
8. Tombol (bisa **diklik** di panel bawah, atau lewat keyboard; huruf keyboard tertulis kecil di pojok tombol):

   | Ikon | Keyboard | Fungsi |
   |:---|:---|:---|
   | ⇄ Ke SIBI/BISINDO | **m** | ganti SIBI ↔ BISINDO (kalau model BISINDO sudah dilatih, A7) |
   | ⎵ Spasi | **SPASI** | sama dengan pose SPASI (tambah spasi + ucapkan kata) |
   | ⌫ Hapus | **BACKSPACE** | sama dengan pose HAPUS (hapus huruf terakhir) |
   | Penghapus · Bersihkan | **c** | bersihkan subtitle |
   | Kamera (dicoret saat mati) · Kamera | **k** | kamera mati/nyala. Saat mati, webcam benar-benar dilepas (lampu kamera padam), MediaPipe berhenti, video jadi gelap bertuliskan *Kamera mati*; subtitle tetap dan Spasi/Hapus/Bersihkan tetap bisa dipakai. Tekan lagi untuk menyalakan (±1 detik) |
   | Telapak tangan (dicoret saat mati) · Deteksi | **d** | deteksi tangan mati/nyala (revisi klien 17-12-2026). Saat mati, **kamera tetap menyala** dan video tetap tampil, tetapi MediaPipe dan model **tidak dijalankan** sama sekali, jadi tidak ada huruf baru yang masuk; chip kiri atas bertuliskan *Deteksi tangan mati*. Subtitle tetap. Status ini tetap diingat walau kamera dimatikan lalu dinyalakan lagi |
   | Speaker · Suara/Bisu | **s** | suara nyala/mati |
   | Buku · Contekan | **h** | gambar abjad mode aktif (panel kanan) |
   | Panah · Layar penuh | **f** | layar penuh nyala/mati (untuk demo) |
   | Power · Keluar | **q** | keluar; subtitle terakhir ikut tercetak di PowerShell |
9. Tanpa suara: tambahkan `--tanpa-suara`. Kamera lain: `--kamera 1`. Langsung layar penuh: `--layar-penuh`. Menutup jendela dengan tombol X juga keluar dengan rapi.
10. **Isyarat kata** (A8) langsung ditulis utuh ke subtitle, diberi spasi, dan diucapkan. Pose HAPUS setelah kata menghapus **kata itu utuh**.

**Tips demo:** cahaya dari depan (bukan dari belakang badan), latar polos, tangan 40–80 cm dari kamera, dan tekan **f** untuk layar penuh. Untuk huruf **R**, silangkan telunjuk dan jari tengah **dengan jelas**. Kalau silangannya setengah-setengah, R mudah terbaca sebagai V (hasil uji live 29-11-2026).

## A7. BISINDO: merekam, melatih, dan berpindah mode ✅
BISINDO memakai langkah yang **sama** dengan SIBI (A4–A6). Bedanya hanya tambahan `--sistem bisindo` di setiap perintah, dan banyak hurufnya memakai **dua tangan**. Program membaca **0, 1, atau 2 tangan** dan belajar sendiri huruf mana yang satu tangan dan mana yang dua tangan, jadi tidak ada daftar yang perlu diisi.

**Persiapan:** siapkan **poster abjad BISINDO dari difabel.id** sebagai contekan (acuan yang dipakai S01). Isyarat BISINDO berbeda-beda antardaerah, jadi pakai **satu acuan yang sama** untuk semua perekam, dan pastikan tim setuju dengan acuan itu.

1. Rekam 26 huruf (ganti `S01` dengan kode orangnya):
   ```powershell
   cd "C:\Rama Pudjiantoro\ClaudeOS\Isyara\Isyara-v2.0"
   & "$HOME\.venvs\isyara\Scripts\python.exe" scripts\rekam.py --sistem bisindo --penanda S01
   ```
   Di kiri atas tertulis `BISINDO | S01 | ...`. Di bawah petunjuk ada **"Tangan terlihat: 2"** (hijau) atau **": 1"** (kuning). Untuk huruf dua tangan, tekan SPASI hanya kalau sudah **hijau**. Saat merekam, angka `(tangan: 2)` harus tetap 2.
2. **Tips dua tangan:** kedua tangan masuk layar seluruhnya, dan usahakan jari tidak saling **menutupi** di depan kamera. Kalau satu tangan tertutup tangan lainnya, MediaPipe kehilangan tangan itu. Kalau perlu, mundur sedikit (±60–80 cm) supaya kedua tangan muat.
3. Pose perintah, **sama** dengan SIBI (pose SPASI buatanmu dan tos untuk HAPUS):
   ```powershell
   cd "C:\Rama Pudjiantoro\ClaudeOS\Isyara\Isyara-v2.0"
   & "$HOME\.venvs\isyara\Scripts\python.exe" scripts\rekam.py --sistem bisindo --penanda S01 --huruf SPASI,HAPUS
   ```
4. Cek data:
   ```powershell
   cd "C:\Rama Pudjiantoro\ClaudeOS\Isyara\Isyara-v2.0"
   & "$HOME\.venvs\isyara\Scripts\python.exe" scripts\cek_data.py --sistem bisindo
   ```
   Baris **"Jumlah tangan per huruf"** menunjukkan porsi frame dua tangan per huruf. Huruf dua tangan idealnya mendekati 100%, huruf satu tangan 0%. Kalau ada **PERHATIAN** (huruf di antara 10–90%), rekam ulang huruf itu dengan kedua tangan terlihat jelas. Pastikan juga HAPUS tidak tertukar dengan huruf BISINDO yang telapaknya terbuka.
5. Latih:
   ```powershell
   cd "C:\Rama Pudjiantoro\ClaudeOS\Isyara\Isyara-v2.0"
   & "$HOME\.venvs\isyara\Scripts\python.exe" scripts\latih.py --sistem bisindo
   ```
   Hasilnya `models\bisindo.joblib`.
6. Jalankan aplikasi seperti biasa (A6), lalu tekan **m** untuk berpindah **SIBI ↔ BISINDO**. Selama 2 detik muncul tulisan **"Mode: BISINDO"**, dan kanan atas berubah menjadi `BISINDO | ...`. Subtitle tidak terhapus saat berpindah. Untuk langsung mulai di BISINDO: `scripts\jalankan.py --sistem bisindo`.
7. Kalau model BISINDO belum dilatih, tombol **m** hanya menampilkan *"Model sistem lain belum dilatih"*. Mode SIBI tetap jalan normal.

## A8. Isyarat kata: tambah, ubah, rekam ulang, hapus (CRUD) ✅
Selain huruf, tim bisa membuat isyarat untuk **kata utuh**, misalnya HALO atau TERIMA KASIH. Syaratnya isyarat itu **diam** (pose ditahan). Semua dilakukan di **Kelola Isyarat** (A0):

| Mau apa? | Tombol | Yang terjadi |
|:---|:---|:---|
| Tambah | **+ Tambah Kata Baru** | Tulis katanya → pilih nomor perekam → jendela rekam terbuka (3 sesi, klik **Rekam**) → menutup sendiri → model **otomatis dilatih** → muncul hasil uji → **Pakai Model Baru** atau **Batal**. |
| Ubah teks | **Ubah Teks** | HALO → HALLO **langsung berlaku**, tanpa rekam ulang dan tanpa latih ulang (B13). |
| Tambah data | **Tambah Rekaman** | Rekam contoh dari orang lain (nomor perekam berbeda). Semakin banyak orang, semakin akurat untuk orang baru. |
| Ganti pose | **Rekam Ulang** | Rekam pose baru. Rekaman lama baru dipindah ke `data/arsip/` **setelah** rekaman baru berhasil; kalau dibatalkan, rekaman lama tetap dipakai. Berlaku juga untuk huruf. |
| Hapus | **Hapus Kata** | Kata dan rekamannya dipindah ke `data/sampah/`, lalu model dilatih ulang supaya kata itu tidak muncul lagi. Bisa dikembalikan lewat **Sampah (Pulihkan)**. |
| Model lama | **Kembalikan Model Lama** | Memakai lagi salah satu dari 5 model terakhir (B14). |

- Huruf A–Z, SPASI, dan HAPUS adalah **bawaan**: tidak bisa dihapus atau diganti teksnya, tapi bisa direkam ulang.
- Mode SIBI membaca **satu** tangan. Isyarat kata dua tangan dibuat di **BISINDO**.
- Teks kata: huruf, angka, spasi, `-`, atau `'`, maksimal 30 karakter. Tidak boleh sama dengan huruf/perintah bawaan atau kata lain di sistem yang sama.
- Lewat PowerShell (pengembang): kata dibuat dari menu, lalu direkam dengan `scripts\rekam.py --penanda S01 --label K001` (ID kata terlihat di `data\raw\<sistem>\kosakata.json`).

## A9. Versi website (cicilan 1, dicoba di laptop) 🔧
Website memakai model yang sama dengan aplikasi laptop, tapi berjalan di **browser**: laptop, dan nanti HP. Rekam dan latih tetap dilakukan di aplikasi laptop.
1. Setiap selesai melatih model, salin model ke website:
   ```powershell
   cd "C:\Rama Pudjiantoro\ClaudeOS\Isyara\Isyara-v2.0"
   & "$HOME\.venvs\isyara\Scripts\python.exe" scripts\ekspor_web.py
   ```
   Isinya: `web/model/*.json` dan gambar contekan. Suara dibuat terpisah dengan `scripts\suara_web.py` (venv build `isyara-suara`, butuh internet), hanya kalau `aset/kata_umum.txt` berubah.
2. Jalankan server kecil, lalu buka **http://localhost:8765/web/** di Chrome atau Edge:
   ```powershell
   cd "C:\Rama Pudjiantoro\ClaudeOS\Isyara\Isyara-v2.0"
   & "$HOME\.venvs\isyara\Scripts\python.exe" -m http.server 8765 --bind 127.0.0.1
   ```
3. Klik **Mulai kamera** (atau tekan **K**), lalu izinkan kamera. Tombol dan shortcut sama dengan aplikasi laptop (A6), termasuk **Kamera (K)** untuk mematikan/menyalakan kamera tanpa menutup halaman dan **Deteksi (D)** untuk menghentikan pembacaan tangan sementara kamera tetap menyala, kecuali Keluar (cukup tutup tab). Mode SIBI/BISINDO dipilih di kanan atas.
4. **Tidak butuh internet dari pihak lain** (sejak 08-12-2026): MediaPipe versi browser, model tangan, dan font disimpan di `web/vendor/` (±27 MB, dicek SHA-256 dengan versi resmi). Halaman hanya memuat file dari alamatnya sendiri, jadi juga jalan offline kalau dibuka dari laptop (`localhost`). Video **tidak** dikirim ke mana pun.
5. **Di HP:** buka https://ndalemaitech.github.io/isyara/ (kamera butuh HTTPS, T36). Tombol **Balik** berpindah kamera depan/belakang; tombol ini hanya muncul di layar sentuh. Halaman sengaja tidak bisa di-zoom supaya ketukan ganda tidak mengganggu; gambar contekan tetap bisa diperbesar dengan diketuk.
6. **Uji paritas (T35):** memastikan pembaca tangan versi browser memberi tebakan yang sama dengan versi Python. Peragakan beberapa huruf berganti-ganti selama ±30 detik:
   ```powershell
   cd "C:\Rama Pudjiantoro\ClaudeOS\Isyara\Isyara-v2.0"
   & "$HOME\.venvs\isyara\Scripts\python.exe" scripts\rekam_uji_web.py --sistem sibi
   ```
   Lalu buka alamat `uji.html` yang dicetak di akhir. Syarat lulus: tebakan dan sisi tangan ≥95% sama. Rekaman ada di `data/uji_web/` dan **tidak ikut repo**, karena wajah perekam ikut terekam.
7. **Deploy (v2.0):** buat paket website, lalu unggah **isi** foldernya ke hosting statis HTTPS (hosting: GitHub Pages di repo `ndalemaitech/isyara`, branch `gh-pages`, isinya = isi ZIP ini):
   ```powershell
   cd "C:\Rama Pudjiantoro\ClaudeOS\Isyara\Isyara-v2.0"
   & "$HOME\.venvs\isyara\Scripts\python.exe" scripts\bikin_web.py
   ```
   Setiap paket diberi **kode versi** (`?v=...`, sidik isi paket) pada alamat file JS/CSS dan data, supaya browser pengunjung tidak pernah mencampur file lama dari cache dengan file baru (T44). Kalau halaman tetap gagal dimuat, tampil pesan *"Halaman gagal dimuat. Tekan Ctrl+Shift+R…"*.
   Hasilnya `%USERPROFILE%\IsyaraRilis\Isyara-web-<versi>.zip`: `index.html`, `css/`, `js/`, `model/`, `audio/`, `contekan/` (tanpa `tests/` dan `uji.html`). Skrip mengecek semua file yang dirujuk halaman ada; kalau ada yang kurang, paket tidak dibuat. Jalankan `ekspor_web.py` dulu setiap model berubah.

---

# BAGIAN B — CARA KERJA DI BALIK LAYAR (langkah demi langkah)

Gambaran utuhnya dulu:

```
 [B1] Buka kamera  →  [B2] Ambil 1 frame + cerminkan  →  [B3] Ubah warna BGR→RGB
        →  [B4] MediaPipe cari tangan & 21 titik  →  [B5] Ambil 63 angka
        →  [B6] Normalisasi (posisi, ukuran, rasio kamera)  →  [B6b] 37 ciri bentuk yang tahan miring
        →  saat REKAM: [B7] simpan ke CSV
        →  saat APLIKASI: [B9] model menebak → [B10] penyaring → subtitle + [B8] suara
 Semua ini diulang ±30 kali per detik, sampai tombol q ditekan.
```

Analogi aplikasi web: **frontend** = jendela kamera (video, titik, subtitle). **Backend** = program Python yang mendeteksi tangan dan menebak isyarat. **Database** = file rekaman CSV dan file model hasil latihan.

## B1. Membuka kamera ✅
```python
# Sumber: src/isyara/kamera.py
def buka_kamera(indeks: int):
    if sys.platform.startswith("win"):
        cap = cv2.VideoCapture(indeks, cv2.CAP_DSHOW)
    else:
        cap = cv2.VideoCapture(indeks)
    if not cap.isOpened():
        raise RuntimeError(
```
Langkahnya:
1. **`cv2.VideoCapture(indeks, ...)`**: meminta OpenCV (library pengolah gambar dan video) membuka webcam. `indeks` adalah nomor kamera: **0** = webcam bawaan, 1 atau 2 = kamera tambahan.
2. **`cv2.CAP_DSHOW`**: di Windows, kamera dibuka lewat **DirectShow**, jalur bawaan Windows yang membuat kamera lebih cepat menyala.
3. **`cap.isOpened()`**: memeriksa apakah kamera benar-benar terbuka. Kalau tidak (misalnya sedang dipakai Zoom), program berhenti dengan pesan yang jelas, bukan layar hitam.
4. Hasilnya adalah objek **`cap`**, yaitu "pegangan" ke kamera yang dipakai di langkah berikutnya.

## B2. Mengambil satu frame dan mencerminkannya ✅
```python
# Sumber: src/isyara/kamera.py
    ok, frame = cap.read()
    if not ok or frame is None:
        return None
    return cv2.flip(frame, 1)
```
1. **`cap.read()`** mengambil **satu gambar** (disebut *frame*) dari kamera. Hasilnya dua: `ok` (berhasil atau tidak) dan `frame`.
2. Bagi komputer, frame adalah **tabel angka berukuran tinggi × lebar × 3**. Di laptop uji: 360 × 640 × 3. Setiap piksel punya 3 angka warna (0–255) dengan urutan **Biru, Hijau, Merah (BGR)**, karena memang begitu standar OpenCV.
3. **`cv2.flip(frame, 1)`** membalik gambar kiri-kanan, jadi terasa seperti bercermin. Angka **1** artinya dibalik secara horizontal.
4. Fungsi ini (`baca_frame`) dipakai oleh **semua program** (cek kamera, rekam, dan aplikasi). Akibatnya, data latihan dan data saat aplikasi berjalan selalu dilihat dari sudut yang sama.

## B3. Perulangan (loop) dan tombol keluar ✅
```python
# Sumber: scripts/cek_kamera.py
    while True:
        frame = baca_frame(cap)
        if frame is None:
            raise RuntimeError("Frame gagal dibaca. Kamera terputus? (T06)")
        hasil = hands.process(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
```
1. **`while True`** artinya ulangi terus: ambil frame → proses → tampilkan → ambil frame berikutnya. Karena terjadi ±30 kali per detik, mata kita melihatnya sebagai video.
2. **`cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)`** mengubah urutan warna dari BGR (standar OpenCV) ke **RGB**, karena MediaPipe membaca gambar dalam RGB. Kalau tidak diubah, warna kulit terbaca salah dan deteksi tangan memburuk.

```python
# Sumber: scripts/cek_kamera.py
        papan.gambar(frame, [("q", "Tutup", True)], frame.shape[0] - 12)
        cv2.imshow(JUDUL, frame)
        if cv2.waitKey(1) & 0xFF == ord("q") or papan.ambil() == "q" or jendela_ditutup(JUDUL):
            break

    cap.release()
    cv2.destroyAllWindows()
```
3. **`cv2.imshow(...)`** menampilkan frame (yang sudah diberi titik, tulisan, dan tombol **Tutup**) ke jendela.
4. **`cv2.waitKey(1)`** menunggu tombol selama 1 milidetik. Perulangan berhenti kalau **q** ditekan, tombol **Tutup** diklik (B12), atau jendela ditutup dengan **X**.
5. **`cap.release()`** melepas kamera supaya bisa dipakai aplikasi lain. **`cv2.destroyAllWindows()`** menutup jendela.

## B4. Mendeteksi tangan dengan MediaPipe ✅
```python
# Sumber: scripts/cek_kamera.py
    hands = mp.solutions.hands.Hands(
        max_num_hands=2, min_detection_confidence=config.CONFIDENCE_DETEKSI
    )
```
1. **MediaPipe** adalah teknologi buatan Google untuk mendeteksi tangan, wajah, dan tubuh. Isyara memakai bagian **Hands**. Modelnya sudah terlatih dari Google, jadi Isyara tidak perlu melatih deteksi tangan sendiri.
2. Detektor ini dibuat **sekali** sebelum perulangan dimulai. **`min_detection_confidence`** = **0,6**, artinya tangan baru dianggap ada kalau MediaPipe minimal 60% yakin. Di `cek_kamera.py` maksimal 2 tangan. Saat rekam dan di aplikasi jumlahnya mengikuti sistem (`MAKS_TANGAN`): **SIBI 1 tangan**, **BISINDO 2 tangan**.
3. Setiap frame diproses dengan **`hands.process(...)`** (lihat B3). Di dalamnya ada dua tahap:
   - Model pertama mencari **di mana telapak tangan berada** di gambar.
   - Model kedua menandai **21 titik penting** (*landmark*) di tangan itu: pergelangan (titik 0), ruas-ruas jari, dan ujung kelima jari (titik 4, 8, 12, 16, 20).
4. Semuanya berjalan di **CPU** laptop memakai TensorFlow Lite. Tulisan `Created TensorFlow Lite XNNPACK delegate for CPU` yang muncul saat start adalah tanda prosesnya.

```python
# Sumber: scripts/cek_kamera.py
        if hasil.multi_hand_landmarks:
            for tangan in hasil.multi_hand_landmarks:
                gambar.draw_landmarks(frame, tangan, mp.solutions.hands.HAND_CONNECTIONS)
```
5. Kalau tangan ditemukan, **`draw_landmarks`** menggambar ke-21 titik (merah) dan garis penghubungnya (putih) di atas frame. Inilah yang terlihat di layar.

## B5. Dari titik menjadi 63 angka ✅
```python
# Sumber: src/isyara/fitur.py
def dari_mediapipe(hand_landmarks) -> np.ndarray:
    return np.array([[p.x, p.y, p.z] for p in hand_landmarks.landmark], dtype=np.float32)
```
Setiap titik punya 3 angka:
- **x** dan **y**: posisi di gambar dalam skala 0–1 (x: 0 = kiri, 1 = kanan; y: 0 = atas, 1 = bawah).
- **z**: perkiraan kedalaman relatif terhadap pergelangan. Makin kecil, makin dekat ke kamera.

Jadi satu tangan = tabel **21 baris × 3 kolom = 63 angka**. Inilah satu-satunya yang dipakai untuk mengenali isyarat. Gambarnya sendiri tidak dipakai lagi.

## B6. Normalisasi: hanya bentuk tangan yang tersisa ✅
Masalahnya: huruf "A" yang diperagakan di pojok layar dan di tengah layar menghasilkan angka berbeda, padahal isyaratnya sama. Begitu juga tangan yang dekat dan yang jauh dari kamera, dan kamera 16:9 dibanding 4:3.
```python
# Sumber: src/isyara/fitur.py
    if rasio is not None:
        titik[:, 1] *= rasio
    relatif = titik - titik[PERGELANGAN]
    ukuran = np.linalg.norm(relatif[PANGKAL_JARI_TENGAH])
    if ukuran < 1e-6:
        raise ValueError("Ukuran telapak nol; landmark tidak valid")
    return (relatif / ukuran).flatten()
```
0. **Koreksi rasio kamera:** MediaPipe memberi x per **lebar** frame dan y per **tinggi** frame. Di kamera 16:9 (640×360) dan 4:3 (640×480), tangan yang sama menghasilkan angka y yang berbeda. Karena itu y dikali `rasio` = tinggi/lebar (16:9 = 0,5625; 4:3 = 0,75), supaya x dan y bersatuan sama. Rasio kamera ikut disimpan di setiap rekaman baru (kolom `rasio`); rekaman sebelum 07-12-2026 dianggap 640×360, kamera laptop Rama saat merekam.
1. **Geser:** semua titik dikurangi posisi **pergelangan (titik 0)**. Pergelangan menjadi (0, 0, 0). Hasilnya, posisi tangan di layar tidak berpengaruh lagi.
2. **Ukur telapak:** hitung jarak pergelangan ke **pangkal jari tengah (titik 9)**.
3. **Skala:** semua titik dibagi ukuran telapak itu. Hasilnya, jarak ke kamera dan besar-kecilnya tangan tidak berpengaruh lagi.
4. **`flatten()`**: tabel 21×3 dijadikan satu deret berisi 63 angka.

**Contoh angka nyata** (tanpa koreksi rasio, supaya mudah dihitung):

| Titik | Posisi asli (x, y, z) | Setelah digeser | Setelah dibagi ukuran telapak 0,2 |
|:---|:---|:---|:---|
| 0 Pergelangan | (0,50; 0,80; 0) | (0; 0; 0) | **(0; 0; 0)** |
| 9 Pangkal jari tengah | (0,50; 0,60; 0) | (0; −0,20; 0) | **(0; −1; 0)** |
| 8 Ujung telunjuk | (0,45; 0,40; −0,05) | (−0,05; −0,40; −0,05) | **(−0,25; −2; −0,25)** |

Kalau tangan yang sama **digeser ke kanan dan dijauhkan** sampai tampak setengah ukurannya, hasil normalisasinya **tetap persis sama** (unit test `test_tidak_terpengaruh_posisi_dan_jarak`). Kamera 16:9 dan 4:3 juga memberi fitur yang sama (`test_kamera_16_9_dan_4_3_memberi_fitur_sama`).

## B6b. Fitur v3: bentuk tangan yang tahan miring ✅
**Masalah (ditemukan 07-12-2026):** saat live, huruf yang bentuknya mirip sering tertukar, terutama SIBI **U/V/R** dan **B** (keluhan Rama). Versi 2 memakai 63 koordinat hasil normalisasi. Normalisasi hanya menghilangkan posisi dan ukuran, **bukan kemiringan tangan**, jadi tangan yang sedikit miring tampak seperti huruf lain. Dibuktikan dengan uji keras pada data asli (B6c).

**Solusinya:** model tidak lagi diberi koordinat mentah, tetapi **37 ciri bentuk** yang diukur relatif terhadap telapak sendiri:
```python
# Sumber: src/isyara/fitur.py
    tekuk = [_sudut(n[r[i + 1]] - n[r[i]], n[r[i + 2]] - n[r[i + 1]]) for r in RUAS_JARI for i in range(3)]
    renggang = [_sudut(n[a2] - n[a1], n[b2] - n[b1]) for (a1, a2), (b1, b2) in RENGGANG]
    jarak = [np.linalg.norm(q[a] - q[b]) for i, a in enumerate(UJUNG_JARI) for b in UJUNG_JARI[i + 1:]]
```
1. **15 sudut tekuk:** setiap jari punya 3 sendi. Jari lurus = sudut kecil, jari menekuk = sudut besar. Membedakan kepalan (A, S, E) dan jari terbuka (B).
2. **5 sudut renggang** antar-jari, termasuk telunjuk-tengah dari pangkal ke ujung. Membedakan **U** (rapat) dan **V** (renggang), serta **B** (rapat) dan **HAPUS** (renggang).
3. **10 jarak antar-ujung jari**, dibagi ukuran telapak. Membedakan jari yang bersentuhan (O, F) dan yang tidak.
4. **1 tanda silang** telunjuk-tengah: **negatif** kalau keduanya bertukar posisi dibanding pangkalnya (huruf **R**). Diukur di "bingkai telapak" (sumbu yang menempel di telapak), jadi tetap terbaca walau tangan miring.
5. **6 angka arah tangan** (arah jari dan arah telapak terhadap kamera). Huruf yang bentuknya sama tapi arahnya beda tetap terbedakan, misalnya SIBI **H/U**, **K/P**, **G/Q**.

Sudut dan jarak tidak berubah walau seluruh tangan dimiringkan atau diputar (dibuktikan `test_tangan_miring_bentuknya_tetap_sama`). Tangan **kiri** di SIBI dicerminkan dulu, jadi anggota tim yang kidal dikenali seperti tangan kanan. Versi fitur sekarang **3** (BISINDO **3+2t2**). Model versi lama otomatis ditolak.

## B6c. Uji keras: kenapa fitur v3 dipilih ✅
Uji biasa (latih 2 sesi, uji sesi ke-3) memakai rekaman orang yang sama di hari yang sama, jadi terlalu mudah: versi 2 dan versi 3 sama-sama ±99%. Uji keras menirukan kondisi live: tangan uji **diputar** ±15°, **dimiringkan** ±20°, atau direkam kamera **4:3**. Data asli S01, model kNN k=9 yang sama:

| Sistem | Uji biasa | Diputar | **Dimiringkan** | Kamera 4:3 | Huruf terburuk |
|:---|:---|:---|:---|:---|:---|
| SIBI v2 → **v3** | 99,2% → **99,3%** | 95,8% → **99,3%** | 84,1% → **99,4%** | 95,0% → **99,3%** | 49% → **93%** |
| BISINDO v2 → **v3** | 98,4% → **98,7%** | 97,3% → **98,7%** | 91,0% → **98,6%** | 96,7% → **98,7%** | 66% → **93%** |

Pada versi 2 dengan tangan dimiringkan, yang tertukar persis seperti keluhan live: Y↔I, **B↔HAPUS**, **U→R/V**, M↔E, T↔X. SVM, ExtraTrees, MLP, dan latihan dengan variasi kemiringan juga dicoba; kNN k=9 tetap terbaik (docs/04-eksperimen.md).

**Uji ujung-ke-ujung (07-12-2026):** aplikasi asli (`jalankan.py`, kamera tiruan, frame rekaman asli) mengeja A–Z dengan **setiap huruf dimiringkan acak hingga ±20°**: subtitle **A–Z lengkap tanpa salah**. Kecepatan tebak: SIBI 2,6 ms, BISINDO 4,8 ms per frame (bagian terberat tetap MediaPipe).

**Sisa yang tertukar ada di rekamannya, bukan di model.** Kesalahan yang tersisa menumpuk di beberapa file rekaman: SIBI `X/S01_20261129_001` (21/100 frame terbaca T), `V/S01_20261129_002` (12 → U), `J/S01_20261129_002` (7 → Z); BISINDO `F/S01_20261203_002` (26 → H), `U/S01_20261203_001` (17 → P), dan lima file lain dengan 5–8 frame. Rekam ulang sesi-sesi itu (Kelola Isyarat → Rekam Ulang) dengan bentuk yang lebih jelas. Angka di atas tetap dari **1 orang**; akurasi untuk orang lain baru terukur setelah ada rekaman S02 dst.

## B7. Merekam: dari tombol SPASI sampai file CSV ✅
Program rekam (`scripts/rekam.py`) punya tiga keadaan yang bergantian, ditambah **pemandu** yang mengatur urutan huruf:

```
 SIAP ──(tekan SPASI)──► HITUNG MUNDUR 3 detik ──► MEREKAM ──(100 frame)──► simpan CSV ──► SIAP
                                                                               │
                         pemandu: sesi huruf ini +1; kalau sudah 3 sesi → pindah ke huruf berikutnya
```
1. **SIAP:** kamera, titik tangan, huruf yang harus diperagakan, dan petunjuk variasi sesi tampil. Kalau tangan tidak terlihat, muncul peringatan merah.
2. **HITUNG MUNDUR:** memberi waktu 3 detik untuk membentuk huruf.
3. **MEREKAM:** setiap frame yang **ada tangannya** diambil 63 angkanya (B5) dan dicatat. Frame tanpa tangan dilewati, jadi semua data yang terkumpul pasti berisi tangan.
4. Setelah 100 frame terkumpul, semuanya disimpan:
```python
# Sumber: src/isyara/dataset.py
    folder = akar / sistem / label
    folder.mkdir(parents=True, exist_ok=True)
    path = file_berikutnya(folder, penanda)
    with path.open("w", newline="", encoding="utf-8") as f:
        tulis = csv.writer(f)
        tulis.writerow(kolom(sistem))
```
- Folder dibuat otomatis per **sistem** dan **huruf**: `data/raw/sibi/A/`. SIBI dan BISINDO dipisah karena huruf yang sama punya bentuk berbeda di kedua sistem.
5. **Pemandu** (`src/isyara/pemandu.py`) mencatat sesi yang selesai untuk huruf itu. Setelah 3 sesi, pemandu pindah ke huruf berikutnya. Logika pemandu dipisah dari tampilan kamera, jadi bisa diuji otomatis tanpa webcam.
- Nama file berisi kode orang, tanggal, dan nomor urut: `S01_20261129_001.csv`. Nomornya selalu lanjut, jadi tidak pernah menimpa file lama.
- Isi CSV: baris pertama nama kolom, lalu satu baris per frame berisi **label, penanda, tangan (Left/Right), dan 63 angka**. CSV **BISINDO** punya kolom tambahan untuk tangan ke-2 (`tangan_2`, `x0_2` … `z20_2`). Kolom itu **kosong** kalau di frame itu hanya ada satu tangan.
- Yang disimpan adalah **angka mentah**, belum dinormalisasi. Kalau cara normalisasi nanti diperbaiki, data lama tetap bisa dipakai tanpa merekam ulang.
- **Tidak ada foto atau video yang disimpan**, hanya angka koordinat tangan. Kode orang wajib berformat `S01`; nama asli ditolak program.

## B8. Membuat dan memutar suara ✅
```python
# Sumber: src/isyara/suara.py
    path = folder / nama_berkas(teks)
    if _wav_valid(path):
        return path
```
1. **Nama file dari teks:** setiap teks diberi nama file tetap, misalnya "Halo, ini Isyara..." → `halo-ini-isyara-...wav`.
2. **Cek simpanan (cache):** kalau file suaranya sudah ada di folder `audio/`, langsung dipakai (±1 milidetik). Langkah 3–5 dilewati.
```python
# Sumber: src/isyara/suara.py
    hasil = subprocess.run(
        ["powershell", "-NoProfile", "-NonInteractive", "-EncodedCommand", script],
```
3. **Kalau belum ada:** Python menyuruh **PowerShell** (bawaan Windows) menjalankan mesin suara Windows (`Windows.Media.SpeechSynthesis`) dengan suara **"Microsoft Andika" (id-ID)**. Teks dikirim lewat *environment variable*, supaya tanda baca seperti koma atau petik tidak merusak perintah.
4. Mesin suara menghasilkan audio, lalu PowerShell menulisnya menjadi **file WAV**. Ini hanya terjadi sekali per teks, sekitar 1 detik.
5. Python memeriksa file itu benar-benar WAV (diawali tanda `RIFF`). Kalau gagal, pesan error dari PowerShell ditampilkan.
```python
# Sumber: src/isyara/suara.py
    flag = winsound.SND_FILENAME | (0 if tunggu else winsound.SND_ASYNC)
    winsound.PlaySound(str(path), flag)
```
6. **Memutar:** `winsound` (bawaan Python di Windows) memutar file WAV. **`SND_ASYNC`** artinya suara diputar **di latar belakang**: program langsung lanjut ke frame berikutnya, jadi video tidak membeku selama suara berbunyi.
7. File di `audio/` ikut diserahkan, sehingga laptop demo bisa memutar suara **tanpa** harus memasang suara Indonesia.

## B9. Model: belajar dan menebak ✅
**Model yang dipakai:** penyetara skala + kNN (k-Nearest Neighbors, k = 9), dari scikit-learn.
```python
# Sumber: src/isyara/model.py
    return make_pipeline(StandardScaler(), KNeighborsClassifier(K_TETANGGA))
```
1. **Penyetara skala (`StandardScaler`):** setiap ciri dibuat berskala sama. Tanpa langkah ini, ciri bernilai kecil seperti tanda silang jari R "kalah suara" oleh ciri bernilai besar.
2. **kNN:** untuk setiap frame baru, cari **9 contoh rekaman** yang paling mirip, lalu ambil label yang paling banyak muncul di antara 9 contoh itu.
3. **Kenapa kNN?** Diuji pada data asli: kNN (99,3%) lebih akurat daripada jaringan saraf MLP dan SVM. Latihannya instan, dan cara kerjanya mudah dijelaskan: "dicocokkan dengan contoh yang paling mirip".

**Menguji dengan jujur** (`model.evaluasi`):
- Data dibagi per **kelompok**. Kelompok yang sedang diuji **tidak pernah ikut dilatih**.
- Kalau sudah ada ≥2 orang: kelompok = **orang**. Ini akurasi pada orang baru, angka yang paling jujur.
- Kalau baru 1 orang: kelompok = **nomor sesi** (001/002/003). Angkanya masih optimis, dan ditandai begitu.
- Setelah diuji, model final dilatih dari **semua** data, lalu disimpan ke `models/sibi.joblib` bersama versi fitur, akurasi, dan daftar penanda.

**Menebak di aplikasi:**
```python
# Sumber: src/isyara/model.py
    daftar = [tangan] if np.ndim(tangan) == 2 else list(tangan)
    peluang = model.predict_proba(fitur.untuk_sistem(sistem, daftar, rasio, sisi)[None, :])[0]
    i = int(np.argmax(peluang))
    return str(model.classes_[i]), float(peluang[i])
```
- SIBI: satu tangan (21 titik) → 37 angka (B6b) → model → **label dan keyakinan**. BISINDO: 1–2 tangan → 103 angka (B11). `rasio` = tinggi/lebar kamera yang sedang dipakai, `sisi` = tangan kiri/kanan dari MediaPipe. Keyakinan = porsi tetangga yang setuju, misalnya 8 dari 9 = 89%.
- Satu tebakan butuh sekitar **1 milidetik**. Bagian paling berat justru MediaPipe, bukan model ini.

## B10. Aplikasi: penyaring, subtitle, dan suara ✅
Setiap frame di `scripts/jalankan.py` melewati urutan ini:
```python
# Sumber: scripts/jalankan.py
            semua_tangan, sisi = tangan_terbaca(hasil, sistem)
            rasio = frame.shape[0] / frame.shape[1]  # tinggi/lebar kamera ini (16:9 = 0,5625; 4:3 = 0,75)
            diam = pemantau[sistem].tambah(fitur.bentuk_tangan(semua_tangan, rasio) if semua_tangan else [])
            if semua_tangan:
                label, yakin = model.tebak(paket[sistem]["model"], semua_tangan, sistem, rasio, sisi)
                if kosakata.jenis(label) == "kata" and label not in teks_kata[sistem]:
                    label, yakin = None, 0.0  # kata sudah dihapus, tapi model belum dilatih ulang
                elif not diam:
                    status = "gerak"  # pose belum jadi / sedang berganti huruf (T37)
            stabil = penyaring.tambah(label, 0.0 if status else yakin)  # frame saat tangan bergerak tidak dihitung
            kejadian = perangkai.tambah(stabil)
            if suara_nyala:
                bunyikan(kejadian, wav)
```
1. **Tebak** (B9): semua tangan yang terlihat dikirim ke model sistem yang sedang aktif (SIBI atau BISINDO). Hasilnya huruf dan keyakinan untuk frame ini. Kalau tidak ada tangan, labelnya `None`. MediaPipe kadang sesaat melaporkan 3 tangan walau dibatasi 2; di BISINDO frame seperti itu dilewati, baik saat rekam maupun di aplikasi (T20).
1b. **Tangan harus diam dulu** (08-12-2026, T37). Model selalu memilih huruf yang *paling mirip*, juga saat tangan baru menuju pose atau sedang berpindah huruf. Dulu, bentuk-bentuk di tengah jalan itu bisa terbaca sebagai huruf lain, sehingga huruf keluar duluan atau beberapa huruf keluar sekaligus. Sekarang `PemantauGerak` membandingkan bentuk tangan dengan 5 frame sebelumnya:
```python
# Sumber: src/isyara/penyaring.py
        if len(self.riwayat) <= self.jeda:
            return False
        return fitur.perubahan_bentuk(self.riwayat[0], bentuk) <= self.batas
```
   - `perubahan_bentuk` = rata-rata pergeseran 21 titik, dalam satuan ukuran telapak, jadi posisi dan jarak tangan ke kamera tidak berpengaruh. Hanya **bentuk** yang dinilai.
   - Kalau berubah lebih dari `batas_gerak`, tebakan frame itu **tidak dihitung** penyaring, dan di layar tampil abu-abu `V · tahan diam…`.
   - `batas_gerak` tidak ditebak: dihitung otomatis saat melatih (`model.kalibrasi`) dari rekaman, yaitu seberapa besar tangan bergetar saat huruf memang **ditahan** (persentil 98). Hasil 08-12-2026: SIBI 0,217, BISINDO 0,343. Disimpan di file model, jadi latih ulang oleh tim otomatis menghitungnya lagi.
   - **Uji (08-12-2026, simulasi dari rekaman asli, sesi yang tidak ikut dilatih):** peralihan antar-huruf yang realistis (jari bergerak tidak bersamaan, ±1 detik): huruf nyasar SIBI **14 → 0** dari 80 peralihan, BISINDO **2 → 0** dari 36. Huruf yang ditahan 1 detik tetap terbaca **52/52** (SIBI & BISINDO). Konsekuensinya, huruf perlu ditahan sedikit lebih lama: ditahan 0,6 detik, BISINDO 46/52 (sebelumnya 52/52), SIBI 51/52 (sama).
   - Yang **tidak** dicoba lagi: menolak pose yang "terlalu jauh" dari semua contoh rekaman. Pada uji yang sama, cara itu tidak mengurangi huruf nyasar, jadi tidak dipakai supaya program tetap sederhana. Batasannya: pose bukan-huruf yang **ditahan diam** tetap bisa terbaca sebagai huruf terdekat. Untuk menghilangkannya, perlu direkam isyarat "netral" (tangan santai) sebagai kelas tersendiri.
2. **Penyaring:** memutuskan apakah huruf sudah **stabil**.
```python
# Sumber: src/isyara/penyaring.py
        self.riwayat.append(label if label is not None and keyakinan >= self.ambang else None)
        if len(self.riwayat) < self.jendela:
            return None
        suara = Counter(x for x in self.riwayat if x is not None)
        if not suara:
            return None
        huruf, jumlah = suara.most_common(1)[0]
        return huruf if jumlah > self.jendela // 2 else None
```
   - Program menyimpan **10 tebakan terakhir**. Tebakan dengan keyakinan di bawah **70%** dicatat sebagai "ragu".
   - Sebuah huruf dianggap stabil kalau menang **mayoritas**, yaitu lebih dari 5 dari 10 frame. Hasilnya, tebakan yang melompat-lompat saat tangan berganti bentuk tidak ikut masuk subtitle.
3. **Perangkai subtitle:** huruf stabil ditambahkan ke subtitle **sekali saja**, walaupun bentuk tangannya ditahan lama. Huruf yang sama baru bisa ditambahkan lagi setelah **jeda minimal 5 frame** tanpa huruf stabil, misalnya tangan diturunkan sebentar. Satu-dua frame ragu di tengah tidak dihitung sebagai jeda, supaya huruf tidak tergandakan sendiri.
4. **Pose perintah** ✅: label `SPASI` dan `HAPUS` melewati penyaring dan aturan "sekali saja" yang sama, tapi tidak ditulis sebagai teks:
```python
# Sumber: src/isyara/penyaring.py
        self.terakhir = stabil
        if stabil == config.LABEL_SPASI:
            return self.spasi()
        if stabil == config.LABEL_HAPUS:
            return self.hapus()
        if stabil in self.teks_kata:
            return self.kata(self.teks_kata[stabil])
        self._tambah(stabil)
        return Kejadian("huruf", stabil)
```
   - Perangkai mengembalikan **Kejadian**: `huruf` (huruf apa yang masuk), `kata` (isyarat kata apa yang masuk, A8), `spasi` (kata ejaan apa yang baru selesai), atau `hapus` (apa yang dihapus). Analogi web: seperti *event* yang dikirim backend ke frontend.
   - Subtitle disimpan sebagai daftar **potongan** (satu huruf, satu spasi, atau satu kata isyarat utuh). `teks_kata` berisi `{ID kata: teks}`, misalnya `{"K001": "HALO"}` (B13).
   - `kata()` menulis kata utuh lalu spasi; kalau sebelumnya ada ejaan yang belum diberi spasi, spasi ditambahkan dulu.
   - `spasi()` mengambil kata terakhir, yaitu teks setelah spasi sebelumnya, lalu menambah spasi. Kalau subtitle kosong atau sudah berakhir dengan spasi, tidak terjadi apa-apa dan tidak ada suara.
   - `hapus()` membuang **satu potongan terakhir**: satu huruf, satu spasi, atau satu kata isyarat utuh.
   - **HAPUS yang ditahan** (07-12-2026) mengecualikan aturan "sekali saja", meniru tombol backspace yang ditahan:
```python
# Sumber: src/isyara/penyaring.py
            if stabil == config.LABEL_HAPUS and waktu >= self.hapus_berikut:
                # Pose HAPUS DITAHAN: seperti menahan tombol backspace, hapus berulang.
                self.hapus_berikut = waktu + config.HAPUS_ULANG_JEDA
                return self.hapus()
```
     Hapus pertama langsung; setelah ditahan `HAPUS_ULANG_TUNDA` = **1 detik**, hapus lagi setiap `HAPUS_ULANG_JEDA` = **0,5 detik** (2 potongan per detik; sebelum 08-12-2026: 0,6 dan 0,25 detik, terlalu cepat, T38). Angka ini bisa diubah di `config.py`, lalu jalankan `ekspor_web.py` supaya website ikut. Dihitung dengan jam, bukan jumlah frame, jadi kecepatannya sama di laptop cepat atau lambat. Satu-dua frame ragu di tengah tidak memutus hapus berulang.
5. **Suara:**
```python
# Sumber: scripts/jalankan.py
    if kejadian.jenis == "huruf" and kejadian.teks in wav:
        suara.putar(wav[kejadian.teks])  # async: video tidak membeku (T07)
    elif kejadian.jenis == "spasi":
        suara.ucapkan_latar(kejadian.teks.lower())  # huruf kecil: dibaca sebagai kata, bukan dieja
```
   - **Huruf baru:** file WAV-nya sudah disiapkan saat aplikasi mulai, jadi langsung diputar async (B8).
   - **Kata selesai:** kata bisa apa saja, jadi WAV-nya belum tentu ada. Membuatnya butuh ±1 detik. Kalau dikerjakan di loop utama, video membeku selama itu. Karena itu pembuatan dan pemutarannya dikerjakan di **thread terpisah** (pekerja latar belakang):
```python
# Sumber: src/isyara/suara.py
    def kerja():
        with _kunci:
            try:
                putar(buat_wav(teks, folder))
```
   - `_kunci` memastikan pekerja jalan satu per satu, supaya dua kata tidak ditulis ke file yang sama bersamaan. WAV kata tersimpan di `audio/`, jadi kata yang sama berikutnya langsung terdengar. Kata dikirim dalam **huruf kecil** ("halo", bukan "HALO") supaya mesin suara membacanya sebagai kata, bukan mengejanya.
   - Tombol SPASI dan BACKSPACE memanggil `spasi()` dan `hapus()` yang sama, jadi hasilnya persis sama dengan pose.
6. **Tampilan** (`src/isyara/tampilan.py`, 08-12-2026). Analogi web: `jalankan.py` = *controller*, `tampilan.py` = *view*/CSS. Setiap frame, `jalankan.py` mengumpulkan semua yang perlu tampil ke dalam satu `Keadaan`, lalu `tampilan` menyusun kanvas:
```python
# Sumber: scripts/jalankan.py
        kanvas = tampilan.susun(frame, keadaan, papan.mouse)
        papan.atur(tampilan.kotak)
```
   - **Ringkas (08-12-2026, permintaan Rama: video lebih besar):** panel bawah dari 200 jadi 64 piksel (lebar 1280), tombol 46 piksel dengan ikon yang menonjol dan label kecil, subtitle di tengah. Website: header 64→39 px, panel bawah 168→64 px; di layar 1535×806 video naik dari 1021×574 ke 1250×703 (+50% luas), dan video kini boleh diperbesar melebihi resolusi kamera (`object-fit: contain`). Di layar sempit atau saat contekan membuat panel kurang dari 960 px, subtitle pindah ke baris sendiri di atas tombol (container query). Dijaga `tests/test_tampilan.py` (tinggi panel, satu baris, subtitle di tengah, tidak menabrak tombol, petunjuk keyboard tidak menabrak ikon).
   - Kanvas = **video utuh** + panel bawah (subtitle + tombol) **di luar video** + panel contekan di kanan (kalau dibuka). Video 640×360 diperbesar ke lebar 1280 supaya teks tetap tajam saat layar penuh.
   - Teks digambar dengan **Pillow** memakai font Plus Jakarta Sans (`aset/fonts`, lisensi OFL), karena font bawaan OpenCV kaku dan tidak bisa diganti. Ikon tombol diambil dari font ikon bawaan Windows (Segoe Fluent Icons / Segoe MDL2 Assets), jadi tidak ada unduhan atau library tambahan; di komputer tanpa font itu, tombol berisi tulisan saja.
   - `papan.atur(...)` memberi tahu `PapanTombol` (B12) posisi tombol yang baru digambar, jadi klik mouse tetap dicocokkan dengan kotak yang benar.
   - Supaya fps tidak turun, kanvas dipakai ulang dan panel hanya digambar ulang kalau isinya berubah (subtitle baru, tombol disorot, contekan dibuka). Diukur 08-12-2026: tambahan rata-rata **±1 ms per frame** (T32).
   - Kalau subtitle terlalu panjang, yang tampil adalah bagian akhirnya.
7. **Kamera mati/nyala** (tombol **k**, v2.0, 08-12-2026). Semua langkah di atas hanya jalan kalau `kamera_nyala`. Saat dimatikan: `cap.release()` (webcam dilepas), video diganti layar gelap, MediaPipe tidak dipanggil, dan loop melambat ke ±30 putaran per detik supaya hemat CPU. Riwayat penyaring dikosongkan saat mati dan saat nyala lagi, jadi huruf sebelum kamera mati tidak terbawa; subtitle tetap. Ikon "kamera mati" = ikon kamera dari font Windows + garis coret yang digambar sendiri (`IKON_CORET` di `tampilan.py`). Di website: `getUserMedia` dihentikan (`track.stop()`), dan setiap kamera dinyalakan, loop diberi nomor baru (`putaran`) supaya tidak pernah ada dua loop sekaligus walau tombol ditekan cepat berulang. Diuji: E2E kamera tiruan (HALO → mati → nyala → A = "HALO A"; MediaPipe 0 kali saat mati; kamera dibuka lagi tepat 1 kali) dan di browser (mode gambar uji).
8. **Deteksi mati/nyala** (tombol **d**, v2.0.3, revisi klien 17-12-2026). Bedanya dengan Kamera: webcam **tidak** dilepas. Frame tetap dibaca (`baca_frame`) dan ditampilkan, tetapi langkah MediaPipe (`detektor[sistem].process`), fitur, dan model dilewati. Analogi web: kamera = koneksi ke server, deteksi = "pause" pada pemrosesan; koneksinya tetap hidup. Riwayat penyaring dikosongkan setiap tombol ditekan supaya huruf sebelum mati tidak terbawa; subtitle tetap. Ikon = telapak tangan terbuka yang digambar sendiri (`ikon_telapak` di `tampilan.py`, karena font ikon Windows 10 dan 11 tidak punya ikon yang sama), dicoret saat mati. Di website: `keadaan.deteksi` di `app.js`; saat `false`, `prosesFrame` hanya menggambar frame dan tidak memanggil `detectForVideo`. Diuji 17-12-2026: E2E laptop (kamera + MediaPipe tiruan, huruf H terus terlihat): nyala → "H"; mati 58 frame → MediaPipe 0 kali, kamera tetap dibaca 58 frame, video tetap tampil, subtitle tetap "H"; nyala lagi → "HH". Website (Chromium): MediaPipe 0 kali selama 67 frame mati, stream kamera tetap `live`, status deteksi tetap setelah Kamera mati → nyala; tampilan HP 375 px muat.

**Uji ujung-ke-ujung:** model asli dan **frame tangan asli dari rekaman** disuapkan ke program untuk mengeja "ISYARA", lalu SPASI, lalu "A". Hasil subtitle: **"ISYARA A"**, suara: I-S-Y-A-R-A-A. Bagian program selain MediaPipe sanggup sekitar 129 frame per detik, jadi kecepatan aplikasi di laptop ditentukan oleh MediaPipe dan kamera.

**Uji pose perintah (29-11-2026, simulasi tanpa kamera):** urutan tebakan disuapkan ke penyaring dan perangkai, termasuk tebakan acak 1–3 frame di setiap peralihan pose. Hasilnya: `HALO` + SPASI + `ISYARA` + SPASI menghasilkan subtitle "HALO ISYARA " dan dua kata diucapkan (HALO, ISYARA). `ISYRA` + HAPUS ×2 + `ARA` menghasilkan "ISYARA". (Sejak 07-12-2026 HAPUS yang ditahan menghapus berulang; uji: `test_hapus_ditahan_terus_menghapus_seperti_backspace`, dan di uji ujung-ke-ujung pose HAPUS yang ditahan 100 frame menghapus 10 huruf terakhir.) Uji live 03-12-2026 di mode BISINDO dilaporkan lancar (B11).

## B11. BISINDO: dua tangan ✅
Masalahnya: banyak huruf BISINDO dibentuk dari **dua tangan yang saling menyentuh**. Bentuk masing-masing tangan saja tidak cukup. Model juga perlu tahu **di mana tangan yang satu terhadap tangan lainnya**.

1. **Urutkan tangan kiri-kanan di layar.** Label Left/Right dari MediaPipe kadang tertukar saat dua tangan menempel, sedangkan posisi pergelangan di layar jauh lebih stabil.
```python
# Sumber: src/isyara/fitur.py
    daftar = [np.asarray(t, dtype=np.float32) for t in daftar_tangan][:2]
    return sorted(daftar, key=lambda t: t[PERGELANGAN, 0])
```
2. **103 angka per frame:** bentuk tangan kiri-layar (37, sama seperti SIBI, B6b) + bentuk tangan kanan-layar (37) + **hubungan kedua tangan** (28) + jumlah tangan (1). Tangan tidak dicerminkan, karena di BISINDO posisi kiri/kanan ikut menentukan arti. Kalau hanya ada satu tangan, bagian tangan kedua dan hubungannya diisi 0.
```python
# Sumber: src/isyara/fitur.py
        geser = (kanan[PERGELANGAN] - kiri[PERGELANGAN]) / ukuran
        jarak = [np.linalg.norm(kiri[a] - kanan[b]) / ukuran for a in UJUNG_JARI for b in UJUNG_JARI]
```
   - `geser` (3 angka): posisi pergelangan kanan dilihat dari pergelangan kiri.
   - `jarak` (25 angka): jarak setiap ujung jari kiri ke setiap ujung jari kanan. Angka kecil berarti jari menempel. Inilah yang membedakan huruf-huruf yang tangannya saling menyentuh.
   - Keduanya dibagi **ukuran telapak**, jadi jarak tangan ke kamera tidak berpengaruh (sama seperti normalisasi B6).
3. **Semua frame rekaman ikut dilatih**, termasuk saat jumlah tangan terbaca keliru. MediaPipe kadang sesaat kehilangan satu tangan (misalnya F dan X), atau menempelkan dua kerangka di satu tangan (misalnya O dan R). Versi awal membuang frame seperti itu, dan ternyata merugikan karena di aplikasi frame yang sama tetap muncul. Uji pada data asli 03-12-2026 (26 huruf, 1 orang, lintas sesi, diuji ke **semua** frame): dibuang **96,8%**, ikut dilatih **98,6%**.
4. **Model BISINDO = penyetara skala + PCA + kNN.** PCA memadatkan 103 angka menjadi **40 angka inti**.
```python
# Sumber: src/isyara/model.py
    if sistem == "bisindo":
        return make_pipeline(StandardScaler(), PCA(PCA_BISINDO, random_state=0), KNeighborsClassifier(K_TETANGGA))
```
   Alasannya **kecepatan**. Diuji 02-12-2026 di laptop Rama (fitur versi lama, 177 angka): kNN dengan 177 angka butuh ±12 ms per frame, cukup untuk menurunkan aplikasi ke bawah 15 fps. Dengan PCA, waktunya ±4,6 ms (setara SIBI), dan akurasi tidak turun (uji pembanding: 92,4% → 92,2%; SIBI dengan PCA tetap 99,2%). SIBI tidak memakai PCA, supaya model SIBI yang sudah teruji tidak perlu dilatih ulang.
5. **Pindah mode di aplikasi (tombol m):**
```python
# Sumber: scripts/jalankan.py
        elif tombol == ord("m"):
            baru = sistem_berikutnya(sistem, paket)
```
   Saat aplikasi mulai, semua model yang sudah dilatih dimuat. Setiap sistem punya detektor MediaPipe sendiri (SIBI 1 tangan, BISINDO 2 tangan). Saat berpindah, riwayat penyaring dikosongkan supaya tebakan sistem lama tidak terbawa, tapi subtitle tetap.
6. **Versi fitur:** model BISINDO menyimpan versi `3+2t2` (fitur satu tangan versi 3 + fitur dua tangan versi 2). Kalau salah satunya berubah, model lama ditolak dan diminta latih ulang.

**Uji tanpa kamera (02-12-2026):** 9 test otomatis khusus BISINDO lulus, termasuk urutan tangan, CSV 1–2 tangan, serta latih, simpan, muat, dan tebak. Simulasi ujung-ke-ujung dengan kamera tiruan: `rekam.py --sistem bisindo` (2 tangan, 4% frame tangan kedua hilang) → `cek_data.py` → `latih.py` (100% pada data sintetis) → model termuat. Simulasi `jalankan.py`: eja SIBI "HALO" dari frame rekaman asli + pose SPASI → tombol **m** → eja BISINDO A, B (dua tangan), C, C, HAPUS, A, SPASI → tombol **m** → I. Hasil subtitle: **"HALO ABCA I"**. **Uji live (03-12-2026, 1 orang, perekamnya sendiri):** Rama melaporkan uji live lancar, dan aplikasi mengucapkan kata `abcdefghijklmnopqrstuvwxyz` (subtitle A–Z utuh, berkas `audio/` 21:02). Fps saat dua tangan terlihat dan hitungan benar/salah per huruf tidak dicatat.

## B12. Launcher dan tombol klik ✅
Analogi web: **launcher** (`src/isyara/launcher.py`, Tkinter bawaan Python) adalah halaman dashboard. Jendela kamera dibuka sebagai **proses terpisah**, seperti membuka tab baru:
```python
# Sumber: src/isyara/launcher.py
        self.proses = subprocess.Popen(perintah, stdout=log_script, stderr=subprocess.STDOUT,
                                       cwd=str(lingkungan.PROGRAM), creationflags=TANPA_JENDELA,
```
1. Kalau kamera atau MediaPipe bermasalah, yang tertutup hanya jendela kamera; menu tetap hidup. Output script dialihkan ke `log/<script>.log`.
2. Script kamera melaporkan hasil akhirnya dalam file JSON kecil (`--hasil`), seperti *response* `{ok, pesan}`:
```python
# Sumber: src/isyara/proses.py
    except Exception as e:
        traceback.print_exc()  # masuk ke file log (launcher mengalihkan output ke log/)
        tulis_hasil(path_hasil, ok=False, pesan=ramah(str(e)), teknis=f"{type(e).__name__}: {e}")
```
   `ramah()` menerjemahkan error teknis menjadi kalimat untuk orang awam, misalnya *"Kamera tidak bisa dibuka. Tutup aplikasi lain yang memakai kamera..."*.
3. **Tombol klik di jendela kamera** (`src/isyara/tombol.py`): tombol digambar (di jendela aplikasi oleh `tampilan.py`, B10; di jendela rekam/cek kamera langsung di atas frame), lalu posisi klik mouse dicocokkan dengan kotaknya. OpenCV sudah menyesuaikan posisi mouse saat jendela diperbesar atau layar penuh.
```python
# Sumber: src/isyara/tombol.py
        if event == cv2.EVENT_LBUTTONUP:
            for kode, x1, y1, x2, y2 in self.kotak:
                if x1 <= x <= x2 and y1 <= y <= y2:
                    self.antrian.append(kode)
```
   Kode tombol sama dengan tombol keyboard lama (`m`, `q`, spasi, ...), jadi klik dan keyboard menjalankan perintah yang persis sama.
4. Latih model berjalan di **thread latar** dengan jendela "mohon tunggu", supaya menu tidak "Not Responding". Hanya satu menu Isyara yang boleh terbuka (dua menu akan berebut kamera).

## B13. Kosakata: ID tetap, teks bisa diganti ✅
```python
# Sumber: src/isyara/kosakata.py
    kata[id_baru] = {"teks": t, "dibuat": datetime.now().isoformat(timespec="seconds")}
    _simpan(sistem, kata, akar)
```
1. Kata baru diberi **ID tetap** `K001`, `K002`, ... ID dipakai sebagai nama folder rekaman (`data/raw/sibi/K001/`) dan label di model. Teks yang tampil disimpan terpisah di `data/raw/<sistem>/kosakata.json`.
2. Karena itu **Ubah Teks** cukup mengubah satu baris JSON. Analogi database: ID = *primary key*, teks = kolom yang boleh diedit.
3. ID tidak pernah dipakai ulang, termasuk ID yang ada di sampah, supaya rekaman lama tidak pernah tertukar dengan kata baru.
4. File JSON ditulis ke file sementara dulu lalu diganti sekaligus (`replace`), jadi tidak pernah setengah jadi walau laptop mati mendadak.
5. Kalau kata sudah dihapus tetapi model belum dilatih ulang, tebakan kata itu diabaikan di aplikasi (tidak muncul sebagai "K001").

## B14. Latih ulang yang aman ✅
```python
# Sumber: src/isyara/model.py
    if path.is_file():
        cadangkan(path, sistem)
```
1. Setiap model baru disimpan, model lama **dicadangkan** ke `models/cadangan/` (5 terakhir), dan bisa dikembalikan lewat **Kembalikan Model Lama**.
2. Hasil uji ditampilkan **sebelum** model baru dipakai. Isyarat dengan akurasi di bawah 80% diberi peringatan "posenya mirip isyarat lain".
3. Uji jujur dengan data campuran: isyarat yang direkam ≥2 orang diuji **lintas orang**; isyarat yang baru direkam 1 orang (misalnya kata baru) diuji **lintas sesi** dan ditandai "masih optimis":
```python
# Sumber: src/isyara/model.py
    jumlah_orang = df.groupby("label").penanda.nunique()
    banyak = set(jumlah_orang[jumlah_orang >= 2].index)
```
4. Isyarat yang rekamannya di bawah 50 frame tidak ikut dilatih (diberi tahu di hasil), supaya satu rekaman yang batal tidak merusak model.

## B15. Paket, instalasi, dan pembaruan ✅
**Masalah yang diselesaikan:** (1) laptop tim tidak boleh perlu PowerShell/Python; (2) MediaPipe 0.10.14 sudah tidak bisa di-*pip install* (T24); (3) **Smart App Control** Windows 11 memblokir exe tanpa tanda tangan digital, termasuk hasil PyInstaller (T25).

1. **Tanpa exe buatan sendiri.** Isyara dijalankan oleh `pythonw.exe` resmi (bertanda tangan Python Software Foundation) yang ikut di dalam paket, bersama library hasil salinan venv Rama yang sudah terbukti jalan.
2. **Mark of the Web.** File yang diunduh lewat browser diberi tanda "dari internet". Dengan tanda itu, Smart App Control memblokir ikon dan `.cmd`. Karena itu ZIP di-**Unblock** sebelum diekstrak, dan installer juga membuang tanda itu dari setiap file yang disalin:
```python
# Sumber: paket/pasang.pyw
            try:
                os.remove(os.path.join(akar, f) + ":Zone.Identifier")
```
3. **Sedikit file di ZIP.** Extract All bawaan Windows hanya ±25 file per detik (17.144 file = 11 menit, T26). Library dan program dibungkus dalam satu `muatan.zip` yang diekstrak installer Python, dan pustaka standar Python dimampatkan ke `python311.zip`. Hasilnya: 361 file, Extract All 9 detik, pemasangan 44 detik.
4. **Program dan data terpisah.** Program di `%LOCALAPPDATA%\Programs\Isyara\app\<versi>\`, data tim (rekaman, model, kata, log) di `%LOCALAPPDATA%\Isyara\`. Saat pertama dibuka, data bawaan (rekaman + model + suara huruf) disalin **sekali** ke folder data.
```python
# Sumber: src/isyara/config.py
DATA = Path(os.environ["ISYARA_DATA"]) if os.environ.get("ISYARA_DATA") else ROOT
```
5. **Pembaruan** memasang versi baru di sebelah versi lama (`app/1.0.1/` di samping `app/1.0.0/`) lalu mengganti `aktif.txt`. Versi sebelumnya disimpan, jadi bisa kembali kalau versi baru bermasalah. Paket yang rusak, salah, atau berisi path mencurigakan ditolak tanpa mengubah apa pun.
6. **Uninstall** lewat Settings → Apps → Isyara. Data tim tetap disimpan, kecuali dipilih ikut dihapus.

## B16. Website: alur yang sama, ditulis ulang dalam JavaScript 🔧
Analogi web: aplikasi laptop adalah "backend Python". Versi website adalah **frontend murni**. Semua langkah B4–B10 dijalankan di browser pengguna, dan server hanya mengirim file statis (HTML, CSS, JS, JSON). Tidak ada framework dan tidak ada proses build.

| Langkah | Aplikasi laptop | Website |
|:---|:---|:---|
| Kamera + cermin | `kamera.baca_frame` | `web/js/app.js` (kanvas dibalik sebelum dibaca) |
| Titik tangan | MediaPipe Python 0.10.14 | MediaPipe Tasks JS 0.10.14 (`HandLandmarker`, disimpan di `web/vendor/mediapipe/`) |
| Fitur 37 / 103 angka | `src/isyara/fitur.py` | `web/js/fitur.js` (terjemahan baris per baris) |
| Model kNN | `models/*.joblib` | `web/js/model.js` + `web/model/*.json` |
| Penyaring + subtitle | `penyaring.py` | `web/js/penyaring.js` |
| Suara | WAV Andika + winsound | rekaman suara neural "Gadis" (`web/audio/*.bin`, MP3), diputar `web/js/suara.js` (sejak v2.0.4, T56) |

1. **Ekspor model.** Browser tidak bisa membaca `.joblib`, jadi isinya disalin ke JSON: angka penyetara skala, PCA (BISINDO), dan semua contoh latih kNN.
```python
# Sumber: scripts/ekspor_web.py
        "skala_mean": daftar(skala.mean_),
        "skala_std": daftar(skala.scale_),
        "pca_mean": daftar(pca.mean_) if pca is not None else None,
        "pca_komponen": daftar(pca.components_) if pca is not None else None,
```
   Angka penyaring (10 frame, 70%, tunda HAPUS) juga diambil dari `config.py` ke `web/model/aturan.json`, bukan diketik ulang.
2. **Bukti hitungannya sama.** `ekspor_web.py` juga menulis 1.000 contoh rekaman asli per sistem beserta jawaban Python. Test JavaScript menghitung ulang dan membandingkannya:
   ```powershell
   cd "C:\Rama Pudjiantoro\ClaudeOS\Isyara\Isyara-v2.0"
   node --test "web/tests/*.test.mjs"
   ```
   Hasil 08-12-2026: selisih fitur terbesar 0,000004; tebakan dan keyakinan sama **1000/1000** (SIBI dan BISINDO); 12 kasus penyaring dari `tests/test_penyaring.py` lulus. Artinya, kalau titik tangannya sama, tebakan website dijamin sama dengan aplikasi laptop.
3. **Label kanan/kiri terbalik (T43, ditemukan dari uji live Rama 08-12-2026):** pada frame yang SAMA, MediaPipe Python menyebut tangan Rama "Right", MediaPipe versi browser "Left". SIBI mencerminkan tangan kiri (B6b), jadi di website tangan kanan ikut dicerminkan dan 7 huruf rusak: C, G, H (H terbaca U 100%), P, Q, T, Z; akurasi SIBI website turun ke 82,4%. Perbaikan: `sisiPython()` di `web/js/fitur.js` menukar label sebelum dipakai (app dan `uji.html`). Bukti: frame H asli terbaca **H 100%** (sebelumnya U 100%), dijaga `web/tests/sisi.test.mjs`. BISINDO tidak memakai label ini, jadi tidak terdampak.
4. **Yang belum terbukti sepenuhnya:** titik tangan browser vs Python pada banyak frame (T35). Pada frame H asli selisihnya rata-rata 3,4 piksel (gambar 1190×670). Uji lengkap: `rekam_uji_web.py` + `web/uji.html` (A9 langkah 6).
5. **Tidak boleh membeku diam-diam (T49, 13-12-2026):** satu frame yang gagal dibaca dilewati, bukan menghentikan aplikasi. Gagal 10 kali berturut-turut: pembaca tangan dibuat ulang. Gagal 30 kali, atau kamera terputus: kamera dimatikan dan muncul pesan *"Tekan K"*; subtitle tetap ada. Pembaca tangan tiap mode juga hanya dimuat sekali (T50).
6. **Kamera belakang (T53):** gambar untuk pembaca tangan selalu dicerminkan, sama seperti saat latihan, karena BISINDO bergantung pada kiri-kanan. Yang dibalik hanya tampilannya.
7. **Suara sama di semua perangkat (T52, 13-12-2026):** suara bawaan HP berbeda-beda (ada yang membaca "huruf besar H"), jadi website tidak memakainya lagi. `scripts/suara_web.py` merekam suara Andika ke dua paket: `huruf.bin` (A–Z + "halo", dimuat di awal) dan `kata.bin` (±600 kata umum dari `aset/kata_umum.txt` + 1.210 suku kata, ±7 MB, dimuat di latar belakang). Kata yang tidak ada di daftar dirangkai dari suku kata, misalnya "rama" = "ra" + "ma": suaranya sama, tapi sedikit lebih kaku daripada kata utuh. Supaya sebuah kata terdengar mulus, tambahkan ke `kata_umum.txt` lalu jalankan skripnya.
   **Diperbarui v2.0.4 (17-12-2026, T56):** klien menilai suaranya jelek dan kadang ngawur. Penyebabnya dua: rekaman Andika dikompres 4-bit (ADPCM; diukur berdesis, SNR 19–25 dB) dan suku kata yang direkam terpisah terdengar patah saat dirangkai. Sekarang:
   - **Sumber suara = suara neural Microsoft "Gadis" (`id-ID-GadisNeural`)**, dibuat sekali saat build lewat alat `edge-tts`, disimpan sebagai **MP3 24 kHz** (dibaca browser sendiri lewat `decodeAudioData`, tanpa library). Website tetap tidak memuat apa pun dari luar dan tetap sama di semua perangkat.
   - Cara membuat ulang (laptop Windows, butuh internet; alat build di venv terpisah supaya venv aplikasi tidak berubah):
     ```powershell
     cd "C:\Rama Pudjiantoro\ClaudeOS\Isyara\Isyara-v2.0"
     & "$HOME\.venvs\isyara-suara\Scripts\python.exe" scripts\suara_web.py
     ```
     (Sekali saja sebelumnya: `py -3.11 -m venv "$HOME\.venvs\isyara-suara"` lalu `& "$HOME\.venvs\isyara-suara\Scripts\python.exe" -m pip install edge-tts`.)
   - **Daftar kata diperbanyak** dari ±600 menjadi ±1.500 kata + ±250 nama depan umum (`aset/kata_umum.txt`). Kata di daftar dibaca utuh dan natural. Huruf dibacakan lewat nama hurufnya ("be", "ha", "zet") supaya tidak terdengar seperti huruf Inggris.
   - Kata di luar daftar tetap dirangkai dari suku kata, tetapi disilangkan pelan 25 ms (*crossfade*) supaya tidak patah. Hening di ujung dibuang dan volume disamakan di browser (`rapikan()` di `suara.js`), dengan ambang lunak supaya desis awal "s"/"h" tidak terpotong.
   - Huruf A–Z sudah di-decode saat halaman dimuat, jadi saat mengeja suaranya langsung keluar.
   - `web/dengar.html` = halaman pengembang untuk mendengar semua huruf, contoh kata, dan nama (buka lewat `http://localhost:8765/web/dengar.html`); tidak ikut ke website live.
   - **Catatan izin:** `edge-tts` memakai layanan "Read Aloud" Microsoft Edge. Untuk lomba non-komersial wajar; kalau nanti dipakai komersial, pakai Azure Speech resmi (suara yang sama, ada kuota gratis).
8. **Aturan:** kalau `fitur.py`, `penyaring.py`, atau model berubah, `fitur.js`/`penyaring.js` ikut diubah, `ekspor_web.py` dijalankan ulang, dan `node --test` harus lulus.

---

# BAGIAN C — ALASAN DESAIN DAN BATASAN

| Keputusan | Alasan |
|:---|:---|
| Memakai **titik tangan**, bukan gambar mentah | Gambar mentah butuh ribuan contoh dan kartu grafis. Titik tangan cuma 63 angka, cukup ratusan contoh, ringan, dan tidak menyimpan wajah. |
| **Model dilatih dari data**, bukan aturan manual | Aturan manual ("telunjuk naik = X") gagal untuk isyarat yang mirip dan susah ditambah. Menambah kata cukup dengan merekam data baru. |
| **scikit-learn**, bukan deep learning besar | Untuk isyarat statis dengan ratusan contoh, model klasik sudah cukup, latihannya hitungan detik, dan mudah dijelaskan. |
| **kNN (k=9) + penyetara skala + 37 ciri bentuk yang tahan miring** (BISINDO: + ciri hubungan dua tangan + PCA, B11) | Uji keras pada data asli (B6c): tetap 98,6–99,4% saat tangan dimiringkan atau kamera 4:3, lebih baik daripada SVM, ExtraTrees, dan MLP. Versi lama dengan koordinat mentah turun ke 84% saat tangan miring. |
| **Offline** penuh | Demo tidak bergantung sinyal internet di lokasi. |
| **Jendela OpenCV**, bukan aplikasi web | Video live di browser butuh komponen tambahan yang rawan error. |
| **Suara Windows Andika** dalam file WAV | Suara Indonesia alami, offline, tidak membuat video membeku, dan filenya bisa dibawa. |
| **Python 3.11**, MediaPipe **0.10.14** | Kombinasi stabil. MediaPipe versi ini belum mendukung Python yang lebih baru. Sejak versi ini dihapus dari PyPI (T24), library dikirim sebagai salinan yang sudah terbukti jalan. |
| **Menu Tkinter** + jendela kamera OpenCV | Tkinter bawaan Python (tanpa library baru). Video tetap di OpenCV yang sudah terbukti 17–18 fps. |
| **Python resmi + installer `.pyw`**, bukan exe | Exe tanpa tanda tangan digital diblokir Smart App Control Windows 11 tanpa tombol "Run anyway" (T25). |
| **ID tetap untuk kata** | Teks bisa diganti tanpa rekam/latih ulang; ID tidak pernah dipakai ulang. |
| **Hapus = pindah ke sampah**, rekam ulang = arsip | Orang awam bisa salah klik; semua bisa dikembalikan. |

**Batasan (sampaikan dengan jujur):**
- Isyara mengenali **isyarat statis** (bentuk tangan diam). Isyarat yang maknanya ada pada gerakan belum didukung. Huruf SIBI **J dan Z** dikenali dari pose akhirnya.
- Beberapa huruf SIBI bentuknya mirip (misalnya **M/N/S/T** dan **U/V/R**). Huruf-huruf ini paling rawan tertukar dan butuh data paling beragam. Pada uji live, semua huruf terbaca, dan **R paling sulit**: R hanya terbaca andal kalau jari benar-benar disilangkan.
- SIBI: **satu tangan** per isyarat. BISINDO: **satu atau dua tangan**. Kalau kedua tangan saling menutupi di depan kamera, MediaPipe bisa kehilangan salah satunya, dan huruf itu jadi sulit terbaca (A7).
- BISINDO berbeda-beda antardaerah. Isyara mengenali BISINDO **sesuai acuan yang dipakai saat merekam**.
- Pose **HAPUS** (telapak terbuka) mirip huruf **B**. Keduanya dibedakan dari jari renggang dan jempol terbuka. Kalau sering tertukar, rekam ulang dengan bentuk yang lebih jelas (A4c).
- Isyara mengenali **kata atau huruf satu per satu**, bukan menerjemahkan kalimat lengkap. Klaim yang tepat: *"mengenali N isyarat statis"*.
- Cahaya gelap atau latar sangat ramai bisa menurunkan deteksi tangan.
- Akurasi bergantung pada keragaman data: semakin banyak orang dan kondisi yang direkam, semakin baik.

**Pengembangan berikutnya:** isyarat bergerak (model urutan gerakan seperti LSTM), ekspresi wajah, dan aplikasi HP.

---

# BAGIAN D — FAQ DAN KAMUS

**Bagaimana Isyara mengenali huruf BISINDO yang memakai dua tangan?** Bentuk kedua tangan dibaca, ditambah posisi dan jarak antar-ujung jari kedua tangan (B11). Misalnya jari yang saling menempel menghasilkan jarak kecil.

**Kenapa ada dua mode, SIBI dan BISINDO?** Keduanya sistem isyarat yang berbeda: SIBI satu tangan, BISINDO banyak yang dua tangan, dan bentuk huruf yang sama bisa berbeda. Masing-masing punya data dan model sendiri. Tombol **m** berpindah di antara keduanya (A7).

**Bagaimana Isyara tahu itu tangan?** Isyara memakai MediaPipe Hands dari Google (B4). Modelnya mencari telapak tangan, lalu menandai 21 titik.

**Bagian mana yang dilatih sendiri oleh proyek ini?** Pengenal isyarat (B9). MediaPipe hanya memberi titik-titik tangan. Arti dari bentuk tangan dipelajari dari data rekaman proyek ini.

**Bagaimana huruf R (jari bersilang) bisa dibedakan dari U?** Lewat ciri "tanda silang" (B6b): kalau ujung telunjuk dan jari tengah bertukar posisi dibanding pangkalnya, nilainya negatif. U dan V dibedakan oleh sudut renggang telunjuk-tengah.

**Kenapa dulu U/V/R dan B sering tertukar saat live, padahal akurasinya 99%?** Angka 99% diuji dengan rekaman orang yang sama dan posisi tangan yang mirip. Saat live, tangan sering sedikit miring, dan fitur versi 2 ikut "melihat" kemiringan itu sebagai bentuk yang berbeda. Fitur versi 3 mengukur bentuk relatif terhadap telapak, jadi tahan miring (B6b, B6c).

**Bagaimana menghapus banyak huruf sekaligus?** Tahan pose HAPUS. Setelah 1 detik huruf terus terhapus 2 per detik, seperti menahan backspace (A6, B10).

**Berapa akurasinya?** 99,3% saat diuji lintas sesi dengan data 1 orang. Angka ini masih optimis. Akurasi pada orang baru diukur setelah ada data dari beberapa orang.

**Kenapa posisi tangan di layar tidak berpengaruh?** Karena normalisasi (B6): titik digeser ke pergelangan, lalu dibagi ukuran telapak.

**Kenapa gambar harus diubah dari BGR ke RGB?** Karena OpenCV menyimpan warna dalam urutan Biru-Hijau-Merah, sedangkan MediaPipe membaca Merah-Hijau-Biru (B3).

**Berapa banyak data yang dibutuhkan?** Per huruf: 3 sesi × 100 frame per orang, dari minimal 3 orang (sekitar 900 frame per huruf), ditambah 1 orang lain untuk ujian.

**Bagaimana dengan huruf J dan Z di SIBI yang bergerak?** Untuk MVP, keduanya dikenali dari **pose akhirnya**. Ini batasan yang disebutkan terbuka.

**Kenapa tidak memakai gambar abjad dari internet sebagai data?** Karena satu gambar per huruf terlalu sedikit, dan ilustrasi bukan tangan asli. Model perlu ratusan contoh tangan asli dari beberapa orang. Gambar abjad dipakai sebagai **contekan** saat merekam.

**Apakah butuh internet atau GPU?** Tidak keduanya. Semua berjalan di CPU laptop, offline.

**Apakah wajah disimpan?** Tidak. Hanya 63 angka koordinat tangan per frame, dan orang ditulis sebagai kode (B7).

**Bagaimana menambah kata baru?** Di aplikasi: Kelola Isyarat → **+ Tambah Kata Baru** → rekam → model dilatih otomatis (A8). Tidak perlu mengubah kode. Suaranya dibuat otomatis kalau suara Indonesia terpasang di Windows; kalau belum, huruf tetap bersuara dan Cek Laptop memberi tahu cara memasangnya.

**Apakah Isyara butuh internet atau hak admin untuk dipasang?** Tidak keduanya (A0, B15).

**Kalau ada masalah di laptop tim, bagaimana membantunya dari jauh?** Tim klik **Laporan Masalah** lalu mengirim file ZIP-nya; pembuat aplikasi bisa membantu lewat Quick Assist dan mengirim ZIP pembaruan (A0).

**Kenapa suaranya tidak membuat video macet?** Karena diputar async di latar belakang (B8). Suara kata baru dibuat di thread terpisah (B10).

**Bagaimana memberi spasi dan menghapus huruf tanpa keyboard?** Dengan pose perintah: pose **SPASI** untuk spasi (sekaligus mengucapkan kata), pose **HAPUS** (lima jari terbuka seperti tos) untuk menghapus huruf terakhir (A4c, A6).

**Kenapa kata diucapkan saat spasi, bukan saat setiap huruf?** Setiap huruf tetap diucapkan saat masuk. Saat spasi, kata yang sudah utuh diucapkan sekali lagi supaya pendengar menangkap katanya, bukan hanya ejaannya.

**Kenapa hasilnya tidak berkedip?** Karena voting 10 frame dan ambang keyakinan 70% (B10).

**Bagaimana menulis huruf kembar seperti "LL"?** Turunkan tangan sebentar di antara kedua huruf. Tanpa jeda, huruf yang ditahan hanya dihitung sekali (B10).

| Istilah | Arti singkat |
|:---|:---|
| **Frame** | Satu gambar dari video. Webcam mengirim ±30 frame per detik. |
| **Piksel / BGR / RGB** | Titik warna terkecil pada gambar; urutan 3 angka warnanya (Biru-Hijau-Merah atau Merah-Hijau-Biru). |
| **Landmark** | Titik penting pada tangan (ada 21), misalnya ujung jari atau pergelangan. |
| **Normalisasi** | Merapikan angka supaya posisi dan ukuran tangan tidak berpengaruh. |
| **Model** | Program yang belajar pola dari contoh, lalu bisa menebak contoh baru. |
| **Training (latihan)** | Proses model belajar dari data rekaman. |
| **Label** | Nama isyarat yang benar untuk sebuah contoh, misalnya "A". |
| **Penanda** | Orang yang memperagakan isyarat saat direkam (S01, S02, …). |
| **Akurasi** | Persentase tebakan benar pada data ujian. |
| **Confidence (keyakinan)** | Seberapa yakin model atas tebakannya, 0–100%. |
| **Penyetara skala** | Mengubah setiap ciri ke skala yang sama, supaya tidak ada ciri yang mendominasi hanya karena angkanya besar. |
| **kNN** | Model yang menebak dengan mencari k contoh paling mirip (Isyara: k = 9). |
| **PCA** | Cara memadatkan banyak angka menjadi sedikit angka inti tanpa membuang informasi pentingnya. Dipakai BISINDO supaya tebakan tetap cepat. |
| **Cache** | Simpanan hasil yang sudah pernah dibuat, supaya tidak perlu dibuat ulang. |
| **Async** | Dua pekerjaan berjalan bersamaan tanpa saling menunggu. |
| **venv** | Folder khusus berisi Python dan library proyek, terpisah dari program lain. |
| **CPU / GPU** | Prosesor utama laptop / kartu grafis. Isyara cukup dengan CPU. |

**Peta folder:**
```
Isyara-v2.0/
├── GUIDELINE.md      ← dokumen ini
├── README.md         ← setup teknis singkat
├── requirements.txt  ← daftar library dan versinya
├── scripts/          ← program yang dijalankan: menu.pyw (A0), cek_setup, cek_kamera, cek_suara, rekam, latih, jalankan
├── paket/            ← B15: bikin_paket.py, pasang.pyw (installer), mulai.pyw, PANDUAN.html, BACA DULU.txt
├── aset/             ← ikon aplikasi, fonts/ (Plus Jakarta Sans), contekan/ (gambar abjad)
├── src/isyara/       ← "mesin" utama
│   ├── launcher.py   ← B12: menu utama bertombol
│   ├── tombol.py     ← B12: tombol klik di jendela kamera
│   ├── tampilan.py   ← B10 langkah 6: tampilan jendela kamera (font, ikon, panel, contekan)
│   ├── proses.py     ← B12: hasil script kamera + pesan error ramah
│   ├── kosakata.py   ← B13: CRUD isyarat kata
│   ├── pelatih.py    ← B14: latih + uji + simpan (dipakai latih.py dan tombol)
│   ├── lingkungan.py ← B15: folder program/data, pengaturan, log, data bawaan
│   ├── pembaruan.py  ← B15: pasang versi baru, kembali ke versi sebelumnya
│   ├── pemandu.py    ← B7: urutan huruf & sesi saat merekam
│   ├── config.py     ← angka pengaturan (0,6 · 10 frame · 70% · SIBI 1 / BISINDO 2 tangan · versi fitur 3, dua tangan 2 · HAPUS ulang 1/0,5 dtk)
│   ├── kamera.py     ← B1–B2: buka webcam, ambil frame, cermin
│   ├── fitur.py      ← B5–B6b: 21 titik → normalisasi (+ rasio kamera) → 37 ciri bentuk; B11: dua tangan → 103 angka
│   ├── model.py      ← B9: latih, uji jujur, simpan, muat, tebak
│   ├── penyaring.py  ← B10: voting 10 frame + perangkai subtitle
│   ├── dataset.py    ← B7: simpan dan baca rekaman CSV
│   └── suara.py      ← B8: buat dan putar suara Bahasa Indonesia
├── data/raw/sibi/    ← rekaman per huruf SIBI (CSV), per folder huruf
├── data/raw/bisindo/ ← rekaman per huruf BISINDO (CSV, 1–2 tangan)
├── models/           ← model hasil latihan
├── audio/            ← file suara per kata (WAV)
├── docs/             ← daftar kosakata + catatan eksperimen
├── web/              ← A9, B16: versi website (HTML/CSS/JS statis); deploy lewat scripts\bikin_web.py
└── tests/            ← pengujian otomatis
```
