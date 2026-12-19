# Prediksi Konsumsi Listrik Harian dan Peringatan Hari Boros

Prototipe **Project Akhir Machine Learning** — Program Studi Informatika, Fakultas Teknik, Universitas Bengkulu.

Aplikasi **Streamlit** ini memprediksi konsumsi listrik harian (kWh) dengan model **Ridge Regression**, menampilkan kisaran wajar dan penjelasan prediksinya, memberi peringatan bila prediksi melewati batas boros yang dapat diatur pengguna, dan pada saat itu menunjukkan kelompok sub-metering yang paling naik belakangan ini.

## Struktur Folder

```text
├── app.py                  # Aplikasi utama Streamlit
├── .streamlit/config.toml  # Tema hijau (warna slider, tombol) dan toolbar minimal
├── model.joblib            # Model Ridge Regression + ukuran evaluasi uji (MAE, galat, presisi, recall)
├── riwayat_harian.csv      # Data konsumsi listrik harian hasil agregasi
├── Notebook Listrik.ipynb  # Notebook EDA, eksperimen, evaluasi, dan analisis error
├── requirements.txt        # Daftar dependensi Python (versi di-pin)
└── README.md               # Dokumentasi proyek
```

> **Catatan:** Dataset mentah `household_power_consumption.txt` (~133 MB) tidak disertakan. Unduh dari sumber asli di bawah bila ingin menjalankan ulang notebook. Aplikasi hanya membutuhkan `model.joblib` dan `riwayat_harian.csv`.

## Sumber Dataset

- **Nama:** Individual Household Electric Power Consumption
- **Sumber:** [UCI Machine Learning Repository](https://archive.ics.uci.edu/dataset/235/individual+household+electric+power+consumption)
- **Lisensi:** CC BY 4.0
- **Cakupan:** Data per menit dari satu rumah tangga di Prancis (Des 2006 – Nov 2010), diringkas menjadi data harian. Hari dengan data kurang dari 90% menit (< 1.296 dari 1.440) dianggap kosong.

### Deskripsi variabel (`riwayat_harian.csv`)

| Kolom | Arti | Satuan |
|---|---|---|
| `waktu` | Tanggal | — |
| `kwh` | Total konsumsi harian = rata-rata `Global_active_power` × 24 | kWh/hari |
| `Dapur` | Sub-metering 1 (mesin cuci piring, oven, microwave) | kWh/hari |
| `Laundry` | Sub-metering 2 (mesin cuci, pengering, kulkas, lampu) | kWh/hari |
| `Pemanas air & AC` | Sub-metering 3 (pemanas air listrik dan AC) | kWh/hari |
| `Lainnya` | `kwh` dikurangi tiga sub-metering (peralatan yang tidak diukur) | kWh/hari |

## Cara Menjalankan Aplikasi

1. Gunakan Python 3.11 atau lebih baru (diuji dengan Python 3.13; `scikit-learn==1.9.1` di-pin sama dengan versi pembuat model).
2. Instal dependensi:
   ```bash
   pip install -r requirements.txt
   ```
3. Jalankan:
   ```bash
   streamlit run app.py
   ```
4. Buka alamat lokal yang muncul di terminal (biasanya `http://localhost:8501`).

## Fitur Utama

Aplikasi punya empat halaman di menu kiri: **Prediksi**, **Kelompok pemakaian**, **Riwayat**, dan **Tentang model**.


- **Prediksi kWh untuk tanggal terpilih** dengan **kisaran wajar** (rentang 80% galat pada data uji) dan penanda bila batas boros berada di dalam kisaran, artinya status tidak pasti.
- **Penjelasan prediksi:** sumbangan tiap faktor (konsumsi kemarin, 7 hari lalu, rata-rata 7 hari, jenis hari, bulan) terhadap prediksi, dihitung dari koefisien Ridge. Ini penjelasan cara model menghitung, bukan sebab-akibat.
- **Batas hari boros dinamis:** batas dapat digeser (awal: persentil ke-75 data latih) tanpa melatih ulang model.
- **Peringatan + petunjuk kelompok:** hanya bila prediksi melewati batas, aplikasi menampilkan kelompok sub-metering yang rata-rata **7 hari terakhirnya** paling naik dibanding **30 hari sebelumnya** (minimal naik 0,5 kWh/hari), disertai saran umum. Tab *analisis pemakaian* menampilkan perbandingan semua kelompok untuk eksplorasi.
- **Unggah CSV sendiri** dengan kolom tanggal, `kwh`, `Dapur`, `Laundry`, `Pemanas air & AC`, `Lainnya`.

## Ringkasan Evaluasi & Keterbatasan

- **Akurasi (data uji kronologis, 276 hari):** MAE Ridge 4,27 kWh, baseline rata-rata 7 hari 4,28 kWh, baseline "kemarin saja" 5,03 kWh. Ridge **setara** dengan baseline rata-rata 7 hari; nilai tambah proyek ada pada peringatan, penjelasan, dan petunjuk kelompok, bukan pada akurasi yang lebih tinggi.
- **Peringatan hari boros:** presisi 0,58 dan recall 0,38 (sekitar 4 dari 10 hari boros terdeteksi; 47 hari boros pada data uji).
- **Kisaran wajar:** persentil 10–90 galat pada data uji, jadi hanya perkiraan kasar dari sampel kecil.
- **Keterbatasan data:** satu rumah di Prancis, tidak berlaku umum untuk rumah tangga Indonesia. Agustus 2008 menunjukkan indikasi rumah kosong (27 dari 31 hari di bawah 12 kWh), bukan efek musim.
- **Keterbatasan rekomendasi:** petunjuk kelompok berbasis tren, bukan bukti sebab-akibat, dan tidak menjamin penghematan.