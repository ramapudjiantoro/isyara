# Daftar Kosakata

**Scope MVP (ditetapkan Rama 29-11-2026): 26 huruf abjad SIBI.** BISINDO ditambahkan 02-12-2026 setelah SIBI dicoba langsung.
Acuan bentuk huruf: gambar abjad SIBI (dipakai sebagai contekan saat merekam, bukan sebagai data latih).

## SIBI (folder data: `data/raw/sibi/<HURUF>/`)
| Label | Arti | Statis? | Tangan | Catatan |
|:---|:---|:---|:---|:---|
| A | Huruf A | Ya | Satu | |
| B | Huruf B | Ya | Satu | |
| C | Huruf C | Ya | Satu | |
| D | Huruf D | Ya | Satu | |
| E | Huruf E | Ya | Satu | |
| F | Huruf F | Ya | Satu | |
| G | Huruf G | Ya | Satu | |
| H | Huruf H | Ya | Satu | |
| I | Huruf I | Ya | Satu | |
| J | Huruf J | Tidak: bergerak, direkam pose akhirnya | Satu | |
| K | Huruf K | Ya | Satu | |
| L | Huruf L | Ya | Satu | |
| M | Huruf M | Ya | Satu | |
| N | Huruf N | Ya | Satu | |
| O | Huruf O | Ya | Satu | |
| P | Huruf P | Ya | Satu | |
| Q | Huruf Q | Ya | Satu | |
| R | Huruf R | Ya | Satu | |
| S | Huruf S | Ya | Satu | |
| T | Huruf T | Ya | Satu | |
| U | Huruf U | Ya | Satu | |
| V | Huruf V | Ya | Satu | |
| W | Huruf W | Ya | Satu | |
| X | Huruf X | Ya | Satu | |
| Y | Huruf Y | Ya | Satu | |
| Z | Huruf Z | Tidak: bergerak, direkam pose akhirnya | Satu | |

### Isyarat kata (ditambahkan 06-12-2026: CRUD lewat aplikasi)
Tim bisa membuat isyarat **kata utuh** sendiri lewat menu **Kelola Isyarat** (GUIDELINE A8). Setiap kata diberi ID tetap (`K001`, `K002`, ...) yang dipakai sebagai nama folder rekaman dan label model; teks yang tampil disimpan di `data/raw/<sistem>/kosakata.json` dan bisa diganti tanpa melatih ulang. Daftar kata yang aktif selalu dilihat di menu Kelola Isyarat (atau file JSON itu), bukan di dokumen ini. Syarat: isyarat **diam**; SIBI satu tangan, kata dua tangan dibuat di BISINDO.

### Pose perintah (ditambahkan 29-11-2026, permintaan Rama)
Direkam dan dilatih seperti huruf (`rekam.py --huruf SPASI,HAPUS`), tapi tidak ditulis ke subtitle.
| Label | Bentuk | Fungsi | Tangan |
|:---|:---|:---|:---|
| SPASI | Pose buatan Rama (wajib beda dari 26 huruf & HAPUS; semua perekam pakai pose yang sama) | Tambah spasi + baca ulang seluruh kalimat ("halo" → "halo namaku") | Satu |
| HAPUS | Lima jari terbuka & renggang, telapak ke kamera (seperti tos) | Hapus huruf terakhir | Satu |

HAPUS rawan tertukar dengan **B** (B: jari rapat, jempol dilipat).

Huruf yang mirip dan rawan tertukar: M/N/S/T, U/V/R, G/H, K/V. Perhatikan di confusion matrix saat evaluasi.

## BISINDO (folder data: `data/raw/bisindo/<HURUF>/`, ditambahkan 02-12-2026)
**Acuan bentuk huruf:** **poster abjad BISINDO dari difabel.id** (dipakai saat merekam S01, dipastikan Rama 03-12-2026). Masih perlu disetujui tim. BISINDO berbeda antardaerah, jadi semua perekam wajib memakai **satu gambar acuan yang sama**.

Kolom **Tangan** tidak perlu diisi manual: program membaca 1–2 tangan dan belajar sendiri. Kolom di bawah diisi dari rekaman S01, 03-12-2026 (`cek_data.py --sistem bisindo`).

| Label | Arti | Statis? | Tangan | Catatan |
|:---|:---|:---|:---|:---|
| A | Huruf A | Ya | Dua | 100% frame terbaca 2 tangan |
| B | Huruf B | Ya | Dua | 100% frame terbaca 2 tangan |
| C | Huruf C | Ya | Satu | 1% frame terbaca 2 tangan |
| D | Huruf D | Ya | Dua | 100% frame terbaca 2 tangan |
| E | Huruf E | Ya | Satu | 5% frame terbaca 2 tangan |
| F | Huruf F | Ya | Dua | 81% frame terbaca 2 tangan |
| G | Huruf G | Ya | Dua | 100% frame terbaca 2 tangan |
| H | Huruf H | Ya | Dua | 88% frame terbaca 2 tangan |
| I | Huruf I | Ya | Satu | 0% frame terbaca 2 tangan |
| J | Huruf J | Tampaknya bergerak (gambar poster kurang jelas), direkam pose diam | Satu | 0% frame terbaca 2 tangan |
| K | Huruf K | Ya | Dua | 100% frame terbaca 2 tangan |
| L | Huruf L | Ya | Satu | 1% frame terbaca 2 tangan |
| M | Huruf M | Ya | Dua | 100% frame terbaca 2 tangan |
| N | Huruf N | Ya | Dua | 100% frame terbaca 2 tangan |
| O | Huruf O | Ya | Satu | 22% frame terbaca 2 tangan |
| P | Huruf P | Ya | Dua | 100% frame terbaca 2 tangan |
| Q | Huruf Q | Ya | Dua | 100% frame terbaca 2 tangan |
| R | Huruf R | Tidak: poster memberi tanda gerak, direkam pose diam | Satu | 8% frame terbaca 2 tangan |
| S | Huruf S | Ya | Dua | 100% frame terbaca 2 tangan |
| T | Huruf T | Ya | Dua | 100% frame terbaca 2 tangan |
| U | Huruf U | Ya | Satu | 7% frame terbaca 2 tangan |
| V | Huruf V | Ya | Satu | 2% frame terbaca 2 tangan |
| W | Huruf W | Ya | Dua | 100% frame terbaca 2 tangan |
| X | Huruf X | Ya | Dua | 83% frame terbaca 2 tangan |
| Y | Huruf Y | Ya | Dua | 100% frame terbaca 2 tangan |
| Z | Huruf Z | Ya | Satu | 7% frame terbaca 2 tangan |
| SPASI | Pose perintah (sama dengan SIBI) | Ya | Satu | Cek tidak bentrok dengan huruf BISINDO (T19) |
| HAPUS | Pose perintah: tos (sama dengan SIBI) | Ya | Satu | Cek tidak bentrok dengan huruf BISINDO (T19) |
