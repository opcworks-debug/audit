# Kalkulator Man Hour dan USD per KG (Streamlit)

Aplikasi input manual. Isi tonase, jumlah MP, Total Price, dan kurs; hasil MAN HOUR per KG dan
USD per KG muncul otomatis.

## Simpan dan riwayat
Klik **Simpan ke server**. Setiap simpan menjadi satu baris riwayat (data lama tidak ditimpa).
Bagian **Riwayat** di bawah menampilkan tabel, grafik per periode, dan tombol untuk membuka data lama.

### Menyimpan ke GitHub (sekali saja)
1. Buat repo baru yang **Private**, misalnya `manhour-data`, dan centang **Add a README file**.
2. GitHub: foto profil, **Settings**, **Developer settings**, **Personal access tokens**, **Fine-grained tokens**, **Generate new token**.
   Pilih **Only select repositories** (repo data saja), lalu **Permissions**, **Contents: Read and write**.
3. Di Streamlit Cloud: **Manage app**, **Settings**, **Secrets**, isi:
```toml
GITHUB_REPO = "NAMAANDA/manhour-data"
GITHUB_TOKEN = "github_pat_xxxx"
APP_PASSWORD = "buat-kata-sandi-sendiri"
```
Jangan pernah mengunggah token ke GitHub. `APP_PASSWORD` mengunci aplikasi supaya orang lain tidak bisa melihat data.
Token punya tanggal kedaluwarsa; jika habis, buat yang baru dan ganti di Secrets.

Di komputer atau server sendiri tanpa token, data disimpan di `riwayat.json` di folder aplikasi.

## Isi proyek
| File | Fungsi |
|---|---|
| `app.py` | Tampilan Streamlit |
| `calc.py` | Seluruh rumus (Python murni, mudah diuji) |
| `store.py` | Simpan dan buka isian |
| `db.py`, `history.py` | Riwayat di server |
| `requirements.txt` | Library: streamlit dan pandas |
| `tests/test_calc.py` | Uji rumus: `python -m unittest discover -s tests -v` |
| `.streamlit/config.toml` | Pengaturan |

## Fitur dan rumus
| No | Fitur | Rumus |
|---|---|---|
| 1 | Input tonase per departemen (KG): PULTRUSION, BMC, FTACKLE, ASSY, MG, masing-masing untuk Produksi dan Cost Control | Selisih = Produksi dikurangi Cost Control, per departemen dan total |
| 2 | Input total MP: FTC, MG, Pult, BMC SMC, Roofing, Assembly | Rata-rata MP = total MP / jumlah hari periode cut-off |
| 3 | Input Total Price (Rp) per field yang sama | - |
| 4 | Input kurs dolar (Rp per 1 USD) | - |
| 5 | MAN HOUR per KG | Tonase / (MP x 173), MP = rata-rata MP dari langkah 2 |
| 6 | USD per KG | Total Price / tonase / kurs |

Periode cut-off: tanggal 21 bulan sebelumnya sampai tanggal 20 bulan terpilih. Jumlah hari dihitung
otomatis (contoh: 21 Okt sampai 20 Nov 2026 = 31 hari) dan bisa diubah manual.

Catatan satuan: tonase dalam KG, Total Price dalam Rupiah, kurs dalam Rp per USD.
Pasangan tonase departemen dengan field MP dan Total Price: FTC = FTACKLE, Pult = PULTRUSION, BMC SMC = BMC, Assembly = ASSY, MG = MG.
Roofing belum punya tonase departemen, jadi hasilnya tanda -.
Setiap hasil ditampilkan untuk dua dasar tonase: Produksi dan Cost Control.
Baris TOTAL memakai total rata-rata MP semua field dan total tonase departemen (dihitung terpisah untuk Produksi dan Cost Control).

---

# Memperbarui repositori GitHub yang sudah ada
Streamlit akan memperbarui aplikasi otomatis setelah file di GitHub berubah.

1. Ekstrak `manhour-cost-streamlit.zip` di komputer.
2. **Hapus file lama yang tidak dipakai lagi**: `engine.py` dan `tests/run_engine.py`.
   - Cara cepat: buka alamat `https://github.com/NAMAANDA/NAMAREPO/delete/main/engine.py`,
     gulir ke bawah, klik **Commit changes**. Ulangi dengan `.../delete/main/tests/run_engine.py`.
   - Atau: klik nama file di GitHub, klik ikon titik tiga (⋯) di kanan atas kotak file, pilih **Delete file**.
3. **Unggah file baru**: buka `https://github.com/NAMAANDA/NAMAREPO/upload/main`, seret seluruh isi folder
   hasil ekstrak (`app.py`, `calc.py`, `store.py`, `db.py`, `history.py`, `requirements.txt`, `README.md`, `.gitignore`, folder `tests`,
   folder `.streamlit`). File dengan nama yang sama akan tertimpa. Klik **Commit changes**.
4. Pastikan `app.py`, `calc.py`, `store.py`, `db.py`, `history.py`, dan `requirements.txt` ada di halaman depan repositori.
5. Tunggu 1 sampai 2 menit lalu muat ulang alamat aplikasi Streamlit Anda. Jika masih tampilan lama,
   buka aplikasi, klik **Manage app** (kanan bawah), lalu pilih **Reboot app**.

# Membuat repositori baru (jika mau terpisah dari yang lama)
1. GitHub: **+** di kanan atas, **New repository**, beri nama, jangan centang README, **Create repository**.
2. Klik **uploading an existing file**, seret seluruh isi folder hasil ekstrak, **Commit changes**.
3. Buka https://share.streamlit.io, **Create app**, pilih repositori itu, Branch `main`,
   Main file path `app.py`, klik **Deploy**.

# Menjalankan di komputer sendiri
```bash
python -m venv .venv
.venv\Scripts\activate            # Mac/Linux: source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```

# Jika bermasalah
| Gejala | Solusi |
|---|---|
| `ModuleNotFoundError: calc` | `calc.py` belum ada di halaman depan repositori. Unggah ke root. |
| Masih tampil aplikasi lama | **Manage app** lalu **Reboot app**, atau tunggu beberapa menit. |
| Deploy gagal | **Manage app**, lihat log merah. |
