# Log Eksperimen

Satu baris per latihan model. Akurasi harus diukur pada **penanda yang tidak ikut dilatih**.

| Tanggal | Oleh | Versi fitur | Data (label / sampel / penanda) | Model | Akurasi uji | Catatan |
|:---|:---|:---|:---|:---|:---|:---|
| 29-11-2026 | Claude (cek data) | 1 | 26 huruf SIBI / 7.800 frame / 1 penanda (S01) | kNN k=5 · MLP (128,64) | **97,1% (kNN) · 95,4% (MLP)**, diuji lintas **sesi**, BUKAN lintas orang (masih optimis) | R lemah (60% salah, tertukar dengan U/V). X→T, I→Y, J→L minor. Rekam ulang R (T14). Akurasi sebenarnya menunggu orang ke-2/3 + orang uji. |
| 29-11-2026 | Claude (analisis R) | 1 → 2 | 26 huruf SIBI / 7.800 frame / S01 (R direkam ulang 17:0x) | kNN k=5/9 · MLP · SVM, dengan/tanpa penyetara skala | v1 kNN: 98,2% (R salah 100/300). **v2 (63 + 11 ciri) + skala + kNN k=9: 99,3% (R salah 19/300)**. MLP 97,4%, SVM 98,6% | MediaPipe melihat silangan R (ujung telunjuk-tengah bertukar di 64–100% frame R, 0% di U/V). Masalahnya ada di model, bukan data. Dipilih v2 + kNN k=9. Lintas sesi, 1 orang (optimis). |
| 29-11-2026 | latih.py | 2 | 26 huruf SIBI / 7800 frame / S01 | scaler + kNN k=9 | **99.3%** lintas sesi (1 orang, masih optimis) | tertukar: X→T (22), R→V (12), R→U (7), G→O (4) |
| 29-11-2026 | latih.py | 2 | 28 huruf SIBI / 8400 frame / S01 | scaler + kNN k=9 | **99.2%** lintas sesi (1 orang, masih optimis) | tertukar: X→T (22), I→Y (12), R→U (9), R→V (8) |
| 03-12-2026 | latih.py | 2+2t1 | 28 huruf BISINDO / 8900 frame / S01 | StandardScaler + PCA + KNeighborsClassifier (k=9) | **98.4%** lintas sesi (1 orang, masih optimis) | tertukar: J→SPASI (18), U→Y (17), R→H (15), F→R (14) |
| 07-12-2026 | latih | 3 | 28 isyarat SIBI / 8400 frame / S01 | StandardScaler + KNeighborsClassifier (k=9) | **99.3%** lintas sesi (1 orang, masih optimis) | tertukar: X→T (21), V→U (12), J→Z (7), Z→J (4) |
| 07-12-2026 | latih | 3+2t2 | 28 isyarat BISINDO / 8900 frame / S01 | StandardScaler + PCA + KNeighborsClassifier (k=9) | **98.7%** lintas sesi (1 orang, masih optimis) | tertukar: F→H (26), U→P (17), I→H (13), X→C (7) |

## Uji keras 07-12-2026: kenapa huruf tertukar saat live (fitur v2 -> v3)
Keluhan Rama 07-12: saat live, SIBI U/V/R dan B sering tertukar, padahal uji lintas sesi 99%. Uji lintas sesi memakai orang dan posisi tangan yang sama, jadi terlalu mudah. Uji keras = latih 2 sesi, uji sesi ke-3 yang tangannya diubah: **diputar** acak +-15 derajat di bidang layar, **dimiringkan** acak +-20 derajat, atau seolah direkam kamera **4:3** (data direkam 16:9). Data asli S01, kNN k=9.

| Fitur / model | Biasa | Diputar | Dimiringkan | Kamera 4:3 | Huruf terburuk | Tertukar utama saat miring |
|:---|:---|:---|:---|:---|:---|:---|
| SIBI v2 (63 koordinat + 11 ciri) | 99,2% | 95,8% | **84,1%** | 95,0% | 49% (R, 4:3) | Y->I 119, B->HAPUS 87, HAPUS->B 73, I->Y 70, M->E 54, U->R 54, U->V 52 |
| SIBI v3 lengkap (+ 63 koordinat bingkai telapak) | 98,7% | 98,6% | 98,7% | 98,7% | 91% | D->C, X->T, R->U |
| **SIBI v3 terpilih (37 ciri: sudut, jarak, silang, arah)** | **99,3%** | **99,3%** | **99,4%** | **99,3%** | **93%** | X->T 16, J->Z 8, V->U 8 |
| SIBI v3 + kNN k=5 | 99,3% | 99,3% | 99,4% | 99,3% | 93% | sama |
| SIBI v3 + SVM (C=10) | 99,0% | 99,0% | 98,5% | 99,0% | 85% | I->Y 43 |
| SIBI v3 + ExtraTrees | 98,1% | 98,2% | 98,1% | 98,1% | 67% | Z->J 93 |
| SIBI v3 + MLP | 99,0% | 99,0% | 98,6% | 99,0% | 89% | V->U 33 |
| SIBI v3 + kNN + latih dengan variasi miring x2 | 99,2% | 99,2% | 99,3% | 99,2% | 93% | tidak menambah |
| BISINDO v2 | 98,4% | 97,3% | **91,0%** | 96,7% | 66% (D miring, P 4:3) | D->P 71, F->E 48, P->D 47 |
| **BISINDO v3 terpilih** | **98,7%** | **98,7%** | **98,6%** | **98,7%** | **93%** | F->H 26, U->P 17 |

Keputusan: fitur v3 (37 ciri per tangan, koreksi rasio kamera, tangan kiri SIBI dicerminkan), model tetap kNN k=9 (BISINDO + PCA 40). Kecepatan tebak: SIBI 2,6 ms, BISINDO 4,8 ms. Uji ujung-ke-ujung `jalankan.py` (frame rekaman asli, tiap huruf dimiringkan acak +-20 derajat): A-Z terbaca lengkap tanpa salah.

Sisa kesalahan (uji lintas sesi v3) menumpuk di rekaman tertentu, tanda bentuk tangan saat merekam kurang jelas. Calon **rekam ulang**: SIBI X/S01_20261129_001 (21/100 -> T), V/S01_20261129_002 (12 -> U), J/S01_20261129_002 (7 -> Z); BISINDO F/S01_20261203_002 (26 -> H), U/S01_20261203_001 (17 -> P), I/S01_20261203_001 (8 -> H), X/S01_20261203_003 (7 -> C), H/S01_20261203_005 (6 -> R), I/S01_20261203_003 (5 -> H), Y/S01_20261203_003 (5 -> S). Semua angka masih dari 1 orang (S01).
| 08-12-2026 | latih | 3 | 28 isyarat SIBI / 8400 frame / S01 | StandardScaler + KNeighborsClassifier (k=9) | **99.3%** lintas sesi (1 orang, masih optimis) | tertukar: X→T (21), V→U (12), J→Z (7), Z→J (4) |
| 08-12-2026 | latih | 3+2t2 | 28 isyarat BISINDO / 8900 frame / S01 | StandardScaler + PCA + KNeighborsClassifier (k=9) | **98.7%** lintas sesi (1 orang, masih optimis) | tertukar: F→H (26), U→P (17), I→H (13), X→C (7) |

### 08-12-2026 — "Terlalu sensitif": syarat tangan diam (T37)
Dua baris latih di atas = model yang sama (akurasi tidak berubah), hanya ditambah kalibrasi `batas_gerak` (SIBI 0,217, BISINDO 0,343).
Simulasi dari rekaman asli: latih tanpa sesi 003, uji pada sesi 003. Peralihan antar-huruf dibuat dengan jari yang bergerak tidak bersamaan.

| Pengaturan | Ditahan 1 dtk | Ditahan 0,6 dtk | Huruf nyasar saat peralihan ±1 dtk | Gerak bebas (huruf nyasar) | Pose antara DITAHAN keluar huruf |
|:---|:---|:---|:---|:---|:---|
| SIBI lama | 52/52 | 51/52 | 14 (dari 80) | 20 | 73/80 |
| SIBI + tangan diam (dipakai) | 52/52 | 51/52 | **0** | 16 | 73/80 |
| SIBI + diam + tolak "terlalu jauh" | 52/52 | 51/52 | 1 | 16 | 73/80 |
| SIBI lama + penyaring 7/10 | 52/52 | 51/52 | 8 | 16 | 73/80 |
| BISINDO lama | 52/52 | 52/52 | 2 (dari 36) | 6 | 32/36 |
| BISINDO + tangan diam (dipakai) | 52/52 | 46/52 | **0** | 3 | 32/36 |

Kesimpulan: syarat tangan diam menghilangkan huruf nyasar saat peralihan; tolak "terlalu jauh" dan penyaring 7/10 tidak sepadan, jadi tidak dipakai. Pose bukan-huruf yang ditahan diam tetap terbaca huruf terdekat (perlu kelas "netral" kalau ingin dihilangkan).
| 19-12-2026 | latih | 3 | 28 isyarat SIBI / 12300 frame / S01, S02, S03 | StandardScaler + KNeighborsClassifier (k=9) | **86.5%** lintas orang | tertukar: U→R (166), T→L (120), Z→Q (100), Z→T (100) |
| 19-12-2026 | latih | 3+2t2 | 28 isyarat BISINDO / 9200 frame / S01, S02 | StandardScaler + PCA + KNeighborsClassifier (k=9) | **97.6%** lintas sesi (belum ada isyarat yang direkam 2 orang, masih optimis) | tertukar: M→N (86), F→H (26), U→P (20), I→H (13) |
