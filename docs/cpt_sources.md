# Bayesian Network CPT Sources & Verification (`docs/cpt_sources.md`)

Dokumen ini berisi hasil verifikasi sumber penelitian, evaluasi kelayakan probabilitas, serta rancangan *Conditional Probability Table* (CPT) untuk modul Bayesian Network pada aplikasi **StunTrack**.

> **Catatan Penting:** Semua angka yang berasal langsung dari publikasi ilmiah atau dataset proyek dipisahkan secara eksplisit dari angka **estimasi/asumsi**. Nilai yang belum memiliki rujukan empiris spesifik untuk populasi Jeneponto ditandai sebagai **BELUM TERVERIFIKASI**.

---

## 1. Bayesian Network Overview

Bayesian Network (BN) pada StunTrack digunakan untuk menghitung **probabilitas risiko stunting** seorang balita berdasarkan faktor risiko lingkungan, sosial-ekonomi, dan riwayat kelahiran yang **tidak tersedia** di dataset antropometri `data/processed/children.csv`.

Peran BN dalam sistem StunTrack:
- **Predictive Query:** Menghitung $P(\text{Stunting} = \text{True} \mid \text{Evidence})$ dari faktor risiko yang diketahui saat skrining (misalnya status BBLR, tinggi badan ibu, kondisi WASH, dan pendapatan keluarga).
- **Diagnostic Query:** Memperkirakan probabilitas faktor penyebab tersembunyi ketika status anak sudah diketahui, misalnya $P(\text{WASHTidakAman} = \text{True} \mid \text{Stunting} = \text{True})$.
- **Integrasi ke Advice Rules:** Probabilitas posterior `Stunting` dari BN dikategorikan menjadi tingkat risiko untuk memicu aturan rekomendasi (*Forward Chaining*) di `core/rules.py`.

---

## 2. Node Definitions

Seluruh node bersifat biner (`True` / `False`):

| # | Nama Node | Definisi Operasional | Kondisi `True` | Kondisi `False` |
|---|---|---|---|---|
| 1 | `PendapatanRendah` | Status ekonomi/pendapatan rumah tangga rendah | Rumah tangga berpendapatan rendah / kuintil ekonomi bawah | Rumah tangga berpendapatan cukup / di atas ambang rendah |
| 2 | `IbuPendek` | *Short maternal stature* (tinggi badan ibu pendek) | Tinggi badan ibu $< 150\text{ cm}$ (definisi umum studi Indonesia) | Tinggi badan ibu $\ge 150\text{ cm}$ |
| 3 | `WASHTidakAman` | Akses *Water, Sanitation, and Hygiene* (WASH) tidak aman | Jamban tidak layak (*unimproved latrine*) dan/atau air minum tidak diolah (*untreated water*) | Sanitasi layak dan air minum aman/diolah |
| 4 | `BBLR` | Berat Badan Lahir Rendah | Berat lahir bayi $< 2.500\text{ gram}$ | Berat lahir bayi $\ge 2.500\text{ gram}$ |
| 5 | `Stunting` | Status stunting balita (0–60 bulan) berdasarkan standar WHO | $\text{HAZ} < -2\text{ SD}$ | $\text{HAZ} \ge -2\text{ SD}$ |

---

## 3. Network Structure

Struktur *Directed Acyclic Graph* (DAG) sesuai rancangan proposal terdiri dari 5 node dan 6 edge berarah:

```text
PendapatanRendah ──────────────────────────┐
       │                                   │
       ▼                                   ▼
 WASHTidakAman ──┐    IbuPendek ──────►  BBLR
                 │        │                │
                 │        ▼                │
                 └───► Stunting ◄──────────┘
```

Daftar hubungan *parent → child*:
1. `PendapatanRendah` $\rightarrow$ `WASHTidakAman`
2. `PendapatanRendah` $\rightarrow$ `BBLR`
3. `IbuPendek` $\rightarrow$ `BBLR`
4. `BBLR` $\rightarrow$ `Stunting`
5. `IbuPendek` $\rightarrow$ `Stunting`
6. `WASHTidakAman` $\rightarrow$ `Stunting`

**Node tanpa parent (Root Nodes):** `PendapatanRendah`, `IbuPendek`.  
**Node dengan parent:** `WASHTidakAman` (1 parent), `BBLR` (2 parents), `Stunting` (3 parents).

---

## 4. Research Sources

Berikut hasil verifikasi terhadap tiga jurnal utama yang tercantum dalam proposal, ditambah satu studi meta-analisis pembanding untuk variabel `IbuPendek`:

### Sumber 1 — Titaley et al. (2019) [BBLR $\rightarrow$ Stunting]
- **Judul Lengkap:** *Determinants of the Stunting of Children Under Two Years Old in Indonesia: A Multilevel Analysis of the 2013 Indonesia Basic Health Survey*
- **Penulis:** Christiana Rialine Titaley, Indang Ariawan, Dhapsari Hapsari, Anifatun Muasyaroh, Michael J. Dibley
- **Tahun & Jurnal:** 2019, *Nutrients*, Vol. 11, Issue 5, Article 1106
- **DOI:** `10.3390/nu11051106` ([https://doi.org/10.3390/nu11051106](https://doi.org/10.3390/nu11051106))
- **Populasi & Sampel:** 24.657 anak usia 0–23 bulan di Indonesia dari data Riskesdas 2013 (*Indonesia Basic Health Survey*).
- **Definisi Variabel:** *Low birth weight* (BBLR) didefinisikan sebagai berat lahir $< 2.500\text{ gram}$; stunting didefinisikan sebagai $\text{HAZ} < -2\text{ SD}$.
- **Hasil Utama:** $\text{aOR} = 2{,}55$ (95% CI: $2{,}05\text{–}3{,}15$).
- **Status:** **TERVERIFIKASI**.

### Sumber 2 — Permatasari et al. (2025) [IbuPendek $\rightarrow$ Stunting — Ditemukan Anomali]
- **Judul Lengkap:** *The accuracy of a novel stunting risk detection application based on nutrition and sanitation indicators in children aged under five years*
- **Penulis:** Tria Astika Endah Permatasari, Yudi Chadirin, Ernirita, Anisa Nurul Syafitri, Devina Alifia Fadhilah
- **Tahun & Jurnal:** 2025, *BMC Nutrition*
- **DOI:** `10.1186/s40795-025-01074-6` ([https://doi.org/10.1186/s40795-025-01074-6](https://doi.org/10.1186/s40795-025-01074-6))
- **Populasi & Sampel:** 316 pasangan ibu-anak usia balita (< 5 tahun) di Bogor, Indonesia (wilayah urban dan rural).
- **Hasil Utama yang Tercatat di Paper:**
  - Wilayah urban: $\text{aOR} = 3{,}321$ (95% CI: $1{,}202\text{–}3{,}051$, $p = 0{,}006$).
  - Wilayah rural: $\text{aOR} = 3{,}927$ (95% CI: $1{,}132\text{–}4{,}281$, $p = 0{,}001$).
- **Status:** **TERVERIFIKASI DENGAN ANOMALI STATISTIK** — Nilai $\text{aOR} = 3{,}321$ untuk wilayah urban berada **di luar** batas atas 95% CI yang tercetak pada paper yang sama ($1{,}202\text{–}3{,}051$). Kemungkinan terdapat kesalahan cetak (*typographical error*) pada publikasi asli sehingga angka `3,32` tidak disarankan digunakan tanpa rujukan pembanding.

### Sumber 2B (Pembanding yang Konsisten) — Amriviana et al. (2023) [IbuPendek $\rightarrow$ Stunting]
- **Judul Lengkap:** *Parental stature as a risk factor for stunting in Indonesia: A systematic review and meta-analysis*
- **Penulis:** Mazaya P. Amriviana, Cut Khairunnisa, Teguh H. Sasongko
- **Tahun & Jurnal:** Agustus 2023, *Narra J*, Vol. 3, Issue 2, e144
- **DOI:** `10.52225/narra.v3i2.144` ([https://doi.org/10.52225/narra.v3i2.144](https://doi.org/10.52225/narra.v3i2.144))
- **Populasi & Sampel:** Tinjauan sistematis dan meta-analisis studi di Indonesia mengenai tinggi badan orang tua dan stunting balita.
- **Hasil Utama:**
  - Ibu pendek saja: *Pooled* $\text{OR} = 1{,}92$ (95% CI: $1{,}71\text{–}2{,}15$).
  - Kedua orang tua pendek: *Pooled* $\text{OR} = 3{,}01$ (95% CI: $2{,}41\text{–}3{,}75$).
- **Status:** **TERVERIFIKASI** (direkomendasikan sebagai rujukan alternatif yang konsisten secara statistik menggantikan `3,32` dari Permatasari et al., 2025).

### Sumber 3 — Torlesse et al. (2016) [WASHTidakAman $\rightarrow$ Stunting]
- **Judul Lengkap:** *Determinants of stunting in Indonesian children: evidence from a cross-sectional survey indicate a prominent role for the water, sanitation and hygiene sector in stunting reduction*
- **Penulis:** Harriet Torlesse, Aidan Anthony Cronin, Susy Katikana Sebayang, Robin Nandy
- **Tahun & Jurnal:** Juli 2016, *BMC Public Health*, Vol. 16, Article 669
- **DOI:** `10.1186/s12889-016-3339-8` ([https://doi.org/10.1186/s12889-016-3339-8](https://doi.org/10.1186/s12889-016-3339-8))
- **Populasi & Sampel:** Anak usia 0–23 bulan dari survei lintas seksional (2011) di tiga kabupaten di Indonesia.
- **Definisi Variabel:** Interaksi antara penggunaan jamban tidak layak (*unimproved latrine*) dan konsumsi air minum tidak diolah (*untreated drinking water*) dibandingkan dengan jamban layak + air diolah.
- **Hasil Utama:** $\text{AOR} = 3{,}47$ (95% CI: $1{,}73\text{–}7{,}28$, $p < 0{,}001$).
- **Status:** **TERVERIFIKASI** (dengan catatan bahwa angka ini merupakan efek interaksi gabungan jamban tidak layak + air tidak diolah).

---

## 5. Odds Ratio Verification

| Faktor Risiko | OR Proposal | Sumber Proposal | OR Terverifikasi | 95% CI & p-value | Catatan Verifikasi |
|---|---|---|---|---|---|
| `BBLR` | 2,55 | Titaley et al. (2019) | **2,55** (aOR) | CI: 2,05–3,15 | Cocok persis dengan paper asli (*Nutrients*, 2019). |
| `IbuPendek` | 3,32 | Permatasari et al. (2025) | **3,321** (urban) / **1,92** (meta-analisis) | Permatasari: CI 1,202–3,051 ($p=0{,}006$)<br>Amriviana: CI 1,71–2,15 | Angka 3,321 ada di paper Permatasari et al. (2025), tetapi **di luar CI 1,202–3,051**. Disarankan memakai *pooled* $\text{OR} = 1{,}92$ dari Amriviana et al. (2023) atau mendiskusikan pemilihan nilai bersama tim sebelum coding. |
| `WASHTidakAman` | 3,47 | Torlesse et al. (2016) | **3,47** (AOR) | CI: 1,73–7,28 ($p < 0{,}001$) | Cocok persis dengan paper asli (*BMC Public Health*, 2016), khusus untuk kondisi interaksi jamban tidak layak + air tidak diolah. |
| `PendapatanRendah` $\rightarrow$ `WASHTidakAman` | - | Tidak ada di proposal | **BELUM TERVERIFIKASI** | - | Tidak tersedia di 3 paper proposal maupun `children.csv`. |
| `PendapatanRendah` $\rightarrow$ `BBLR` | - | Tidak ada di proposal | **BELUM TERVERIFIKASI** | - | Tidak tersedia di 3 paper proposal maupun `children.csv`. |
| `IbuPendek` $\rightarrow$ `BBLR` | - | Tidak ada di proposal | **BELUM TERVERIFIKASI** | - | Tidak tersedia di 3 paper proposal maupun `children.csv`. |

---

## 6. Prior Probabilities

Dataset proyek (`data/processed/children.csv`) hanya memuat data antropometri (27.638 anak di Jeneponto) dan **tidak memiliki kolom** pendapatan, tinggi ibu, WASH, maupun BBLR. Oleh karena itu:

1. **Prior `Stunting` (konteks data & survei resmi):**
   - Data bersih `data/processed/children.csv` (Jeneponto, 2024): **14,08%** (`3.891 / 27.638`).
   - Survei Status Gizi Indonesia (SSGI) 2022 Kabupaten Jeneponto: **38,8%**.
   - Survei Kesehatan Indonesia (SKI) 2023 Nasional: **21,5%**.
   - *Catatan:* Dalam BN, `Stunting` bukan root node sehingga tidak memakai *marginal prior* secara langsung, melainkan **baseline probability** $P_0 = P(\text{Stunting}=1 \mid \text{BBLR}=0, \text{IbuPendek}=0, \text{WASHTidakAman}=0)$ yang harus lebih rendah dari prevalensi marginal (misalnya dikalibrasi agar rata-rata marginal mendekati prevalensi referensi).
2. **Prior `PendapatanRendah`:** **BELUM TERVERIFIKASI** untuk tingkat rumah tangga balita Jeneponto (perlu kalibrasi/asumsi, misalnya $P \approx 0{,}30\text{–}0{,}40$ jika merujuk kuintil bawah/rentan).
3. **Prior `IbuPendek`:** **BELUM TERVERIFIKASI** secara lokal di Jeneponto (perlu asumsi eksplisit, misalnya $P \approx 0{,}25\text{–}0{,}30$).
4. **Prior `BBLR` (marginal nasional sebagai acuan):** SKI 2023 mencatat proporsi BBLR nasional sebesar **6,2%**; distribusi bersyarat berdasarkan `PendapatanRendah` dan `IbuPendek` di Jeneponto masih **BELUM TERVERIFIKASI**.

---

## 7. Conditional Probability Tables (CPT)

Karena data empiris silang (*joint counts*) dari Jeneponto tidak tersedia, rancangan CPT di bawah memisahkan:
- **Bagian yang diturunkan dari OR terverifikasi** (node `Stunting`), dan
- **Parameter estimasi/asumsi awal** yang ditandai **BELUM TERVERIFIKASI** (root nodes, `WASHTidakAman`, dan `BBLR`) agar siap diuji dan dikalibrasi ulang saat implementasi `core/bayes_net.py`.

### A. Root Nodes: `PendapatanRendah` & `IbuPendek`

| Node | Parent | $P(\text{True})$ | $P(\text{False})$ | Asal Nilai & Status |
|---|---|---|---|---|
| `PendapatanRendah` | - | Estimasi: `0,35` | `0,65` | **BELUM TERVERIFIKASI** (asumsi awal proporsi keluarga berpendapatan rendah; bukan angka penelitian lokal). |
| `IbuPendek` | - | Estimasi: `0,25` | `0,75` | **BELUM TERVERIFIKASI** (asumsi awal proporsi ibu tinggi $< 150\text{ cm}$; bukan angka penelitian lokal). |

### B. `WASHTidakAman` (Parent: `PendapatanRendah`)

| `PendapatanRendah` | $P(\text{WASHTidakAman}=\text{True})$ | $P(\text{WASHTidakAman}=\text{False})$ | Asal Nilai & Asumsi |
|---|---|---|---|
| `False` | Estimasi: `0,15` | `0,85` | **BELUM TERVERIFIKASI** — Asumsi awal: akses WASH tidak aman lebih rendah pada keluarga pendapatan cukup. |
| `True` | Estimasi: `0,45` | `0,55` | **BELUM TERVERIFIKASI** — Asumsi awal: keluarga pendapatan rendah memiliki peluang lebih tinggi mengalami keterbatasan sanitasi/air bersih. |

### C. `BBLR` (Parents: `PendapatanRendah`, `IbuPendek`)

Mengacu pada prevalensi BBLR nasional SKI 2023 (~6,2%) sebagai jangkar skala, dengan asumsi peningkatan risiko ketika ibu pendek dan/atau pendapatan rendah:

| `PendapatanRendah` | `IbuPendek` | $P(\text{BBLR}=\text{True})$ | $P(\text{BBLR}=\text{False})$ | Asal Nilai & Asumsi |
|---|---|---|---|---|
| `False` | `False` | Estimasi: `0,04` | `0,96` | **BELUM TERVERIFIKASI** (baseline rendah di bawah rata-rata nasional 6,2%). |
| `False` | `True` | Estimasi: `0,08` | `0,92` | **BELUM TERVERIFIKASI** (efek faktor maternal terhadap BBLR). |
| `True` | `False` | Estimasi: `0,07` | `0,93` | **BELUM TERVERIFIKASI** (efek keterbatasan gizi/ekonomi keluarga). |
| `True` | `True` | Estimasi: `0,14` | `0,86` | **BELUM TERVERIFIKASI** (kombinasi kedua faktor risiko). |

### D. `Stunting` (Parents: `BBLR`, `IbuPendek`, `WASHTidakAman`)

CPT untuk `Stunting` dihitung menggunakan **model logistik aditif (multiplikatif pada odds)** tanpa suku interaksi tambahan:

$$\text{odds}(\text{Stunting} = 1 \mid B, I, W) = \text{odds}_0 \times \text{OR}_{\text{BBLR}}^{B} \times \text{OR}_{\text{IbuPendek}}^{I} \times \text{OR}_{\text{WASH}}^{W}$$

$$P(\text{Stunting} = 1 \mid B, I, W) = \frac{\text{odds}}{1 + \text{odds}}$$

Dengan ilustrasi parameter:
- $\text{OR}_{\text{BBLR}} = 2{,}55$ (Titaley et al., 2019 — **TERVERIFIKASI**)
- $\text{OR}_{\text{WASH}} = 3{,}47$ (Torlesse et al., 2016 — **TERVERIFIKASI**)
- $\text{OR}_{\text{IbuPendek}} = 1{,}92$ (Amriviana et al., 2023 — **TERVERIFIKASI**, direkomendasikan) *atau* $3{,}32$ (Permatasari et al., 2025 — *bermasalah secara statistik*)
- Baseline $P_0 = 0{,}08$ ($\text{odds}_0 = \frac{0{,}08}{0{,}92} \approx 0{,}08696$) — **ASUMSI KALIBRASI** agar prevalensi marginal mendekati data `children.csv` (~14,08%).

Berikut tabel 8 kombinasi menggunakan $\text{OR}_{\text{IbuPendek}} = 1{,}92$ (dan kolom pembanding jika memakai `3,32` dari proposal):

| `BBLR` | `IbuPendek` | `WASHTidakAman` | $P(\text{Stunting}=1)$ [OR Ibu = 1,92] | $P(\text{Stunting}=1)$ [OR Ibu = 3,32] | Keterangan |
|---|---|---|---|---|---|
| `False` | `False` | `False` | **0,080** | **0,080** | Baseline $P_0$ (asumsi kalibrasi) |
| `False` | `False` | `True` | **0,232** | **0,232** | $\text{odds}_0 \times 3{,}47$ |
| `False` | `True` | `False` | **0,143** | **0,224** | $\text{odds}_0 \times \text{OR}_{\text{Ibu}}$ |
| `False` | `True` | `True` | **0,367** | **0,500** | $\text{odds}_0 \times \text{OR}_{\text{Ibu}} \times 3{,}47$ |
| `True` | `False` | `False` | **0,181** | **0,181** | $\text{odds}_0 \times 2{,}55$ |
| `True` | `False` | `True` | **0,435** | **0,435** | $\text{odds}_0 \times 2{,}55 \times 3{,}47$ |
| `True` | `True` | `False` | **0,299** | **0,424** | $\text{odds}_0 \times 2{,}55 \times \text{OR}_{\text{Ibu}}$ |
| `True` | `True` | `True` | **0,602** | **0,722** | Kombinasi 3 faktor risiko |

---

## 8. Probability Calculation Method

1. **Mengapa OR tidak boleh disamakan dengan Probabilitas:**
   - **Odds** adalah rasio peluang kejadian terhadap tidak kejadian: $\text{odds} = \frac{P}{1 - P}$.
   - **Odds Ratio (OR)** adalah rasio antara dua nilai odds ($\frac{\text{odds}_1}{\text{odds}_0}$), bukan rasio probabilitas (*Relative Risk*) dan bukan probabilitas itu sendiri (OR dapat bernilai $> 1$, sedangkan $P \in [0, 1]$).
   - Untuk mengubah OR menjadi probabilitas bersyarat pada CPT, diperlukan **baseline probability** $P_0$ terlebih dahulu, lalu dikonversi melalui $\text{odds}_1 = \text{odds}_0 \times \text{OR}$ dan $P_1 = \frac{\text{odds}_1}{1 + \text{odds}_1}$.
2. **Penggabungan Multi-Faktor Risiko:**
   - Ketika lebih dari satu parent bernilai `True`, digunakan pendekatan model logistik tanpa interaksi ($\log\text{odds} = \beta_0 + \sum \beta_i x_i$, dengan $\beta_i = \ln(\text{OR}_i)$). Pendekatan ini menjamin seluruh nilai probabilitas tetap berada dalam rentang $(0, 1)$ secara matematis tanpa *clipping* paksa.
3. **Metode Inferensi di `core/bayes_net.py`:**
   - Menggunakan **Inference by Enumeration** (sesuai rancangan proposal dan prinsip penulisan algoritma manual pada `team_tasks.md`) untuk menghitung $P(Q \mid E) = \alpha \sum_{h} P(Q, E, h)$ dengan mengekspansi distribusi gabungan berdasarkan faktorisasi DAG:
     $$P(P, I, W, B, S) = P(P)\,P(I)\,P(W \mid P)\,P(B \mid P, I)\,P(S \mid B, I, W)$$

---

## 9. Assumptions and Limitations

1. **Keterbatasan Dataset Lokal:** `data/processed/children.csv` tidak memiliki kolom faktor risiko sosial-ekonomi, tinggi badan ibu, WASH, maupun BBLR. Angka risiko berasal dari literatur eksternal di Indonesia, bukan estimasi langsung dari populasi Jeneponto.
2. **Perbedaan Populasi Studi:** Titaley et al. (2019) dan Torlesse et al. (2016) meneliti anak usia 0–23 bulan, sedangkan StunTrack mencakup balita 0–60 bulan.
3. **Asumsi Independensi & Tidak Ada Interaksi Tambahan:**
   - `PendapatanRendah` dan `IbuPendek` diasumsikan independen secara marginal.
   - Efek `BBLR`, `IbuPendek`, dan `WASHTidakAman` terhadap `Stunting` diasumsikan multiplikatif pada skala odds (tidak ada efek interaksi tambahan di luar masing-masing aOR).
   - Angka $\text{AOR} = 3{,}47$ dari Torlesse et al. (2016) sebenarnya merepresentasikan kondisi terburuk (jamban tidak layak + air tidak diolah).
4. **Anomali pada Sumber Proposal (`IbuPendek`):** Nilai `3,321` pada Permatasari et al. (2025) tidak konsisten dengan interval kepercayaannya (`1,202–3,051`), sehingga disarankan memakai $\text{OR} = 1{,}92$ dari Amriviana et al. (2023) pada implementasi akhir.
5. **Klasifikasi Risiko vs Diagnosis:** Output probabilitas Bayesian Network bersifat **skrining awal** (*decision support*), bukan diagnosis medis klinis.

---

## 10. References

1. **Titaley, C. R., Ariawan, I., Hapsari, D., Muasyaroh, A., & Dibley, M. J. (2019).** Determinants of the Stunting of Children Under Two Years Old in Indonesia: A Multilevel Analysis of the 2013 Indonesia Basic Health Survey. *Nutrients*, 11(5), 1106. DOI: [10.3390/nu11051106](https://doi.org/10.3390/nu11051106)
2. **Permatasari, T. A. E., Chadirin, Y., Ernirita, Syafitri, A. N., & Fadhilah, D. A. (2025).** The accuracy of a novel stunting risk detection application based on nutrition and sanitation indicators in children aged under five years. *BMC Nutrition*. DOI: [10.1186/s40795-025-01074-6](https://doi.org/10.1186/s40795-025-01074-6) *(mengandung anomali CI pada aOR urban)*
3. **Amriviana, M. P., Khairunnisa, C., & Sasongko, T. H. (2023).** Parental stature as a risk factor for stunting in Indonesia: A systematic review and meta-analysis. *Narra J*, 3(2), e144. DOI: [10.52225/narra.v3i2.144](https://doi.org/10.52225/narra.v3i2.144) *(rujukan pembanding yang konsisten untuk `IbuPendek`)*
4. **Torlesse, H., Cronin, A. A., Sebayang, S. K., & Nandy, R. (2016).** Determinants of stunting in Indonesian children: evidence from a cross-sectional survey indicate a prominent role for the water, sanitation and hygiene sector in stunting reduction. *BMC Public Health*, 16, 669. DOI: [10.1186/s12889-016-3339-8](https://doi.org/10.1186/s12889-016-3339-8)
5. **Kementerian Kesehatan RI (2022–2023).** Data Prevalensi Stunting dan BBLR (SSGI 2022 & Survei Kesehatan Indonesia / SKI 2023) sebagai konteks prevalensi nasional dan Kabupaten Jeneponto.
