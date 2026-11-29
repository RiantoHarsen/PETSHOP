# Sistem Informasi Toko Hewan Peliharaan (PetShop)

Flask + SQLite. Tidak perlu install database terpisah (file `petshop.db` dibuat otomatis, sudah berisi 30 data pakan hewan).

## Cara menjalankan
```bash
python -m venv venv
venv\Scripts\activate        # Windows   (Linux/Mac: source venv/bin/activate)
pip install -r requirements.txt
python app.py
```
Buka http://127.0.0.1:5000

## Akun demo

Akun berikut digunakan saat menjalankan aplikasi secara lokal. Saat deploy dengan konfigurasi Render, password admin dan karyawan dibuat acak dari environment variable Render.

| Role      | Username  | Password     |
|-----------|-----------|--------------|
| Admin     | admin     | admin123     |
| Karyawan  | karyawan  | karyawan123  |
| Pelanggan | pelanggan | pelanggan123 |

Pelanggan baru bisa mendaftar sendiri lewat halaman Register.

## Fitur & RBAC
| Role | Hak akses |
|------|-----------|
| Admin | CRUD data user, CRUD data karyawan (akun login karyawan dibuat bersamaan) |
| Karyawan | CRUD data barang, cek pesanan pelanggan (konfirmasi/selesai/batal + stok kembali), cetak struk |
| Pelanggan | cari barang (nama/merek/jenis hewan), keranjang, checkout, lihat riwayat pesanan |

RBAC: decorator `role_required(...)` di `app.py`. Role dibaca ulang dari database di setiap request,
jadi perubahan role langsung berlaku. Akses ke halaman role lain menghasilkan error 403.

## Hosting online (Render)

GitHub Pages hanya melayani berkas statis dan tidak menjalankan Flask atau SQLite. Gunakan layanan web Python seperti Render untuk aplikasi ini.

1. Unggah isi folder proyek ini ke repository GitHub (pastikan `app.py` dan `requirements.txt` berada di root repository).
2. Di Render pilih **New → Blueprint**, lalu hubungkan repository. Render akan membaca `render.yaml` untuk membuat web service.
3. Setelah deploy, lihat nilai `ADMIN_PASSWORD` dan `STAFF_PASSWORD` di environment service untuk masuk sebagai admin atau karyawan.
4. Blueprint demo menggunakan database baru di `/tmp/petshop.db`, terpisah dari file database lama di repository. Untuk mempertahankan data, gunakan disk persisten dan ubah `DB_PATH` ke file di mount path disk, misalnya `/var/data/petshop.db`.

Layanan web gratis Render memakai filesystem sementara dan tidak mendukung disk persisten; data SQLite dapat hilang ketika aplikasi restart atau deploy ulang. Untuk demo, data awal akan dibuat otomatis. Untuk pemakaian toko sungguhan, gunakan database terkelola yang persisten dan ganti kredensial demo.

## Deploy ke Vercel (demo)

Vercel dapat menjalankan Flask sebagai Python Function. Hubungkan repository `RiantoHarsen/PETSHOP` lewat **Add New → Project** di Vercel; framework dan entrypoint Flask dikenali otomatis.

Atur environment variables di Vercel untuk environment Production (dan Preview bila digunakan):

- `SECRET_KEY`: secret acak yang panjang dan tetap.
- `ADMIN_PASSWORD`: password admin baru.
- `STAFF_PASSWORD`: password karyawan baru.
- `DB_PATH`: `/tmp/petshop.db`.

Vercel hanya menyediakan filesystem tulis sementara di `/tmp`. SQLite di sana cocok untuk demo singkat, tetapi data akun, produk, dan pesanan tidak dijamin bertahan atau konsisten antar-instance. Untuk pemakaian berkelanjutan, pindahkan database ke layanan eksternal yang persisten.

## Keamanan
Password di-hash (Werkzeug), query terparameter (anti SQL injection), token CSRF di semua form POST,
stok dikurangi atomik saat checkout. Ganti `SECRET_KEY` (environment variable) saat dipakai sungguhan.

## Struktur
```
app.py            logika, route, RBAC, skema DB, seed data
templates/        admin/ staff/ shop/ + login, register, base
public/static/style.css
petshop.db        dibuat otomatis saat pertama dijalankan
```
Tabel: users, employees, products, orders, order_items.
