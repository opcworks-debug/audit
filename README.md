# Engine Validasi Alokasi Manpower (Streamlit)

Unggah file Excel Alokasi Manpower (periode 21 sampai 20). Aplikasi langsung menampilkan
**rata-rata manpower per sheet** dari kolom tanggal, lalu **memvalidasi** total dan rumus seperti auditor.

## Isi proyek
| File | Fungsi |
|---|---|
| `app.py` | Tampilan Streamlit |
| `engine.py` | Mesin hitung dan validasi (Python murni, bisa dites tanpa Streamlit) |
| `requirements.txt` | Library yang dipasang otomatis oleh Streamlit |
| `.streamlit/config.toml` | Pengaturan (batas unggah 50 MB) |
| `tests/run_engine.py` | Uji lewat terminal |

## Rumus
- **Hari-orang**: jumlah seluruh tanda 1 di kolom tanggal (semua cost center dan shift)
- **MP per hari**: hari-orang pada satu tanggal
- **Rata-rata MP per hari kerja**: hari-orang / jumlah hari yang MP-nya lebih dari 0
- **Rata-rata MP per hari kalender**: hari-orang / jumlah hari periode
- **Hari kerja per orang**: hari-orang / jumlah orang

---

# LANGKAH 1. Siapkan akun dan file
1. Punya akun GitHub (gratis di https://github.com/signup).
2. Ekstrak file `manpower-audit-streamlit.zip` di komputer Anda. Hasilnya satu folder berisi
   `app.py`, `engine.py`, `requirements.txt`, `README.md`, folder `tests`, dan folder `.streamlit`.
   (Folder `.streamlit` dan file `.gitignore` berawalan titik, jadi bisa tersembunyi. Windows: menu
   *View > Hidden items*. Mac: tekan `Cmd + Shift + .`.)

# LANGKAH 2. Buat repositori baru di GitHub
1. Login ke GitHub, klik tanda **+** di kanan atas, pilih **New repository**.
2. **Repository name**: `manpower-audit-streamlit` (boleh nama lain, tanpa spasi).
3. Pilih **Public** (paling mudah untuk Streamlit gratis) atau **Private**.
4. **Jangan** centang "Add a README file", "Add .gitignore", atau "Choose a license".
5. Klik **Create repository**.

# LANGKAH 3. Unggah file ke GitHub
1. Di halaman repositori yang baru kosong, klik link **uploading an existing file**
   (di kalimat "Get started by creating a new file or uploading an existing file").
2. Buka folder hasil ekstrak, pilih **seluruh isinya** (Ctrl+A), lalu seret ke kotak unggah.
   Isi yang diseret: `app.py`, `engine.py`, `requirements.txt`, `README.md`, `.gitignore`,
   folder `tests` dan folder `.streamlit`.
3. Tunggu sampai semua file muncul di daftar, lalu klik **Commit changes**.
4. Cek halaman repositori. `app.py`, `engine.py`, dan `requirements.txt` harus tampil di
   **halaman paling depan** (bukan di dalam folder lain). Ini yang paling sering salah.

> Jangan mengunggah file Excel data ke repositori. Isi file Excel adalah data internal.

# LANGKAH 4. Pasang di Streamlit Community Cloud (gratis)
1. Buka https://share.streamlit.io lalu klik **Continue with GitHub** (login dengan akun GitHub yang sama).
2. Jika diminta, klik **Authorize** agar Streamlit boleh membaca repositori Anda.
   Jika repositori **Private**, beri izin akses ke repositori itu saat diminta.
3. Klik **Create app** (atau **New app**), lalu pilih untuk memasang dari repositori GitHub.
4. Isi formulir:
   - **Repository**: `NAMAANDA/manpower-audit-streamlit`
   - **Branch**: `main`
   - **Main file path**: `app.py`
   - **App URL** (opsional): misalnya `manpower-audit`
5. Klik **Deploy**. Tunggu 1 sampai 3 menit sambil Streamlit memasang library. Setelah selesai,
   aplikasi terbuka otomatis di alamat `https://NAMA.streamlit.app`.
6. Klik **Pilih file / Browse files**, unggah file Excel Anda, dan hasilnya langsung muncul.

Nama tombol di share.streamlit.io bisa sedikit berbeda dari tulisan di atas, tetapi isian
Repository, Branch, dan Main file path selalu ada.

## Memperbarui aplikasi nanti
Ganti file di GitHub (buka file, klik ikon pensil, ubah, **Commit changes**). Streamlit otomatis
memperbarui aplikasi dalam beberapa menit.

## Privasi dan akses
- Di Streamlit Community Cloud, file yang Anda unggah dikirim ke server Streamlit untuk diproses
  selama sesi. Aplikasi ini tidak menyimpannya.
- Aplikasi gratis dari repositori Public bisa dibuka siapa saja yang tahu alamatnya. Untuk
  membatasi, buka menu **Share** pada aplikasi di share.streamlit.io dan atur siapa yang boleh
  melihat (opsi yang tersedia dapat bergantung pada akun Anda).
- Untuk data yang tidak boleh keluar dari perusahaan, jalankan di komputer/server sendiri (bagian di bawah).

## Jika bermasalah
| Gejala | Penyebab dan solusi |
|---|---|
| `ModuleNotFoundError: engine` | `engine.py` tidak ada di halaman depan repositori. Unggah ulang ke root. |
| `ModuleNotFoundError: openpyxl` atau `streamlit` | `requirements.txt` hilang atau salah tempat. Pastikan di root. |
| "Gagal membaca file" | File bukan .xlsx, rusak, atau sheet input tidak berformat sama dengan file sumber. |
| Aplikasi "went to sleep" | Aplikasi gratis tidur bila lama tidak dibuka. Klik **Yes, get this app back up**. |
| Deploy gagal | Buka **Manage app** (kanan bawah) lalu lihat log merah. Kirim isi log ke pembuat. |

---

# Menjalankan di komputer sendiri
```bash
python -m venv .venv
.venv\Scripts\activate            # Mac/Linux: source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py              # buka http://localhost:8501
```

# Uji lewat terminal
```bash
python tests/run_engine.py path/ke/file.xlsx
```
