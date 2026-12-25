# Data Preparation & Pipeline Project

Pipeline Python yang mengolah dataset otomotif mentah menjadi dataset siap pakai untuk analisis atau pemodelan, dalam satu kali eksekusi.

## Dataset

Setiap baris mewakili satu mobil. Kolomnya mencakup merek, bentuk bodi, ukuran, spesifikasi mesin, konsumsi bahan bakar, dan harga.

**Sumber:** `Dataset_Sesi_3.zip` dari mentor AI Engineering Bootcamp, ReWork. File yang diproses adalah `automobileEDA_dirty_training.csv`.

## Struktur Folder

```
data-pipeline-assignment/
├── data/
│   ├── raw/
│   │   └── automobileEDA_dirty_training.csv    dataset mentah, tidak pernah diubah
│   └── processed/
│       └── automobileEDA_processed.csv         hasil pipeline
├── src/
│   └── pipeline.py                             seluruh proses ETL
├── documentation/
│   └── data-flow-diagram.png                   diagram alur data
├── .gitignore
├── README.md
└── requirements.txt
```

## Cara Menjalankan

Jalankan semua perintah dari folder project. Project ini diuji dengan Python 3.15, Pandas 3.1, dan NumPy 2.5.

1. Buat dan aktifkan virtual environment.

   Windows (PowerShell):

   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```

   macOS atau Linux:

   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   ```

2. Instal dependency.

   ```bash
   python -m pip install -r requirements.txt
   ```

3. Jalankan pipeline.

   ```bash
   python src/pipeline.py
   ```

Terminal menampilkan hasil pemeriksaan, cleaning, dan transformasi. Processed dataset tersimpan di `data/processed/automobileEDA_processed.csv`, dan dibuat ulang setiap kali pipeline dijalankan.

## Alur ETL

![Diagram alur data dari raw dataset sampai processed dataset](documentation/data-flow-diagram.png)

| Tahap | Function | Proses |
|---|---|---|
| Extract | `load_data()` | Membaca CSV dari `data/raw/` |
| Transform | `inspect_data()` | Menampilkan kondisi awal data tanpa mengubahnya |
| Transform | `clean_data()` | Merapikan teks dan tanggal, menghapus duplikat, menangani missing values |
| Transform | `transform_data()` | Min-Max Scaling dan encoding |
| Load | `save_data()` | Menyimpan hasil ke `data/processed/` |

## Kondisi Awal Dataset

Input: `data/raw/automobileEDA_dirty_training.csv`, berisi 205 baris dan 30 kolom.

| Pemeriksaan | Temuan |
|---|---|
| Missing values | 17 sel di 7 kolom: `stroke` 4, `horsepower` 3, `price` 3, `transaction_date` 2, `make` 2, `num-of-doors` 2, `horsepower-binned` 1 |
| Duplicate records | 4 baris |
| Tipe data belum sesuai | `transaction_date` terbaca sebagai teks karena memakai 4 format tanggal |
| Kategori tidak konsisten | `make`, `body-style`, `drive-wheels`, dan `fuel-system` berbeda huruf besar/kecil. Sebagian nilai `make` juga memiliki spasi di akhir |
| Salah ejaan | `peugot` pada `make`, seharusnya `peugeot` |
| Data bertentangan | Satu mobil diesel tercatat memakai `mpfi`, sistem injeksi bensin |
| Nilai ekstrem | `compression-ratio` di atas 20 dan `horsepower` 262 |

## Data Cleaning

| Masalah | Kolom | Metode | Alasan |
|---|---|---|---|
| Penulisan tidak konsisten | `make`, `body-style`, `drive-wheels`, `fuel-system` | Hapus spasi di ujung, ubah ke huruf kecil | `BMW` dan `bmw` adalah merek yang sama, tetapi dihitung sebagai dua kategori |
| Salah ejaan | `make` | `peugot` menjadi `peugeot` | Mengikuti ejaan merek yang benar |
| Kategori bermakna sama | `drive-wheels` | `awd` digabung ke `4wd` | Keduanya menggerakkan empat roda, dan `awd` hanya muncul satu kali |
| Data bertentangan | `fuel-system` | Mobil diesel diisi `idi` | Semua mobil diesel lain di dataset memakai `idi` |
| Format tanggal campuran | `transaction_date` | Tiap format dibaca terpisah, lalu disatukan | `02/01/2025` dan `01-03-2025` bermakna ganda. Tanggal naik satu hari per baris, sehingga urutan hari dan bulan tiap format dapat dipastikan |
| Baris terduplikasi | Semua | Dihapus | Baris ganda memberi bobot berlebih pada mobil yang sama |
| Missing | `transaction_date` | Tanggal baris sebelumnya ditambah satu hari | Mengikuti pola tanggal harian pada dataset |
| Missing | `make` | Merek dengan spesifikasi mesin yang sama | Seluruh mobil lain dengan spesifikasi itu bermerek `nissan`. Modus akan mengisinya dengan `toyota` |
| Missing | `num-of-doors` | Modus per `body-style` | Jumlah pintu berkaitan dengan bentuk bodi |
| Missing | `horsepower` | Median per `horsepower-binned` | Kelompok tenaganya diketahui, sehingga lebih tepat daripada median seluruh data |
| Missing | `horsepower-binned` | Ditentukan dari `horsepower` | Mobil itu bertenaga 262 hp, jadi termasuk `High`. Modus akan memberinya label `Low` |
| Missing | `stroke` | Median | Keempatnya bermesin `rotor`, yang tidak memiliki langkah piston. Nilai diisi agar data dapat dipakai model, dan kolom `engine-type_rotor` tetap menandai mobil tersebut |
| Missing | `price` | Baris dihapus | `price` calon target model. Mengisinya berarti menebak jawaban yang akan diprediksi |

Nilai ekstrem dipertahankan karena masuk akal. Seluruh `compression-ratio` di atas 20 berasal dari mobil diesel, dan `horsepower` 262 berasal dari Jaguar bermesin 12 silinder.

### Hasil Cleaning

| Ukuran | Sebelum | Sesudah |
|---|---|---|
| Jumlah baris | 205 | 198 |
| Missing values | 17 | 0 |
| Baris terduplikasi | 4 | 0 |

Dari 7 baris yang dihapus, 4 adalah duplikat dan 3 tidak memiliki `price`.

### Keterbatasan

Beberapa nilai tetap salah meskipun penulisannya valid, misalnya mobil Honda yang tercatat sebagai `Audi`. Kesalahan ini hanya terlihat jika dibandingkan dengan `automobileEDA.csv`. Pipeline tidak memperbaikinya, karena hanya memakai dataset mentah sebagai sumber.

## Data Transformation

### Min-Max Scaling

Rumus: `(x - min) / (max - min)`

Kolom `curb-weight`, `engine-size`, dan `horsepower` dipilih karena rentangnya jauh berbeda: 1488 sampai 4066, 61 sampai 326, dan 48 sampai 262. Kolom `length` dan `width` tidak dipilih karena sudah berskala pada dataset asal.

Hasilnya disimpan sebagai kolom baru berakhiran `_scaled`, sehingga nilai asli tetap dapat dibandingkan.

| Mobil | `curb-weight` | `curb-weight_scaled` | `engine-size` | `engine-size_scaled` | `horsepower` | `horsepower_scaled` |
|---|---|---|---|---|---|---|
| alfa-romero hatchback | 2823 | 0.5178 | 152 | 0.3434 | 154 | 0.4953 |
| audi sedan | 2337 | 0.3293 | 109 | 0.1811 | 102 | 0.2523 |
| jaguar sedan | 3950 | 0.9550 | 326 | 1.0000 | 262 | 1.0000 |

### Encoding

| Kolom | Metode | Alasan | Perubahan |
|---|---|---|---|
| `num-of-doors`, `num-of-cylinders` | Pemetaan ke angka | Teksnya memang berarti angka | Nilai diganti pada kolom yang sama |
| `horsepower-binned` | `Low` 0, `Medium` 1, `High` 2 | Kategorinya berurutan | Nilai diganti pada kolom yang sama |
| `body-style`, `drive-wheels`, `aspiration`, `engine-type`, `engine-location`, `fuel-system` | One-hot encoding | Tidak memiliki urutan, sehingga kode 1, 2, 3 akan menciptakan urutan palsu | 6 kolom diganti menjadi 26 kolom bernilai 0/1 |

| Mobil | `num-of-doors` | `num-of-cylinders` | `horsepower-binned` | `body-style` |
|---|---|---|---|---|
| alfa-romero hatchback | `two` menjadi 2 | `six` menjadi 6 | `Medium` menjadi 1 | `body-style_hatchback` = 1, lainnya 0 |
| audi sedan | `four` menjadi 4 | `four` menjadi 4 | `Medium` menjadi 1 | `body-style_sedan` = 1, lainnya 0 |
| jaguar sedan | `two` menjadi 2 | `twelve` menjadi 12 | `High` menjadi 2 | `body-style_sedan` = 1, lainnya 0 |

Kolom `make` tetap berupa teks sebagai identitas mobil. One-hot encoding akan menambah 22 kolom untuk 198 baris data.

Processed dataset akhir berisi 198 baris dan 53 kolom.
