# Kelas Web Dasar — Belajar HTML

Website belajar HTML berbahasa Indonesia dengan enam materi, kuis akhir, akun siswa, dan progres belajar.

## Jalankan full-stack secara lokal

Persyaratan: Python 3.10 atau yang lebih baru. Tidak ada dependency eksternal.

```bash
python3 server.py
```

Buka <http://127.0.0.1:8000>, lalu buat akun. Database SQLite dibuat otomatis di `data/app.sqlite3`; kata sandi disimpan sebagai hash PBKDF2, bukan teks biasa. Progres dan nilai kuis disimpan per akun.

Konfigurasi opsional melalui environment:

| Variabel | Default | Keterangan |
| --- | --- | --- |
| `HOST` | `127.0.0.1` | Alamat bind server |
| `PORT` | `8000` | Port HTTP |
| `DATABASE_PATH` | `data/app.sqlite3` | Lokasi database SQLite |
| `COOKIE_SECURE` | `false` | Set `true` jika berjalan di belakang HTTPS |

Untuk akses jaringan lain, atur `HOST=0.0.0.0`. Gunakan HTTPS reverse proxy dan set `COOKIE_SECURE=true` sebelum digunakan di internet.

## GitHub Pages

Workflow GitHub Actions di `.github/workflows/deploy-pages.yml` menerbitkan versi statis setiap ada push ke `main`. Aktifkan **Settings → Pages → Build and deployment → Source: GitHub Actions**. URL akan tampil di deployment Pages setelah workflow sukses.

GitHub Pages hanya menyajikan file statis dan tidak menjalankan Python atau SQLite. Di domain `*.github.io`, proyek otomatis memakai mode demo: materi dan kuis dapat digunakan, sedangkan progres/nilai disimpan di browser perangkat tersebut dan akun server tidak tersedia. Untuk sinkronisasi akun lintas perangkat, jalankan backend Python di hosting yang mendukungnya.

## Pemeriksaan

```bash
python3 -m unittest discover -s tests
python3 -m py_compile server.py
node --check script.js
```
