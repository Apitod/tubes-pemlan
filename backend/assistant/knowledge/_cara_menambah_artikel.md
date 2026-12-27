# Cara Menambah Artikel Pengetahuan

File ini diawali garis bawah sehingga tidak diindeks sebagai dokumen pengetahuan.

Letakkan artikel pariwisata tambahan berformat `.md` atau `.txt` di folder `backend/assistant/knowledge/`. Gunakan judul markdown `#` untuk judul dokumen dan `##` untuk subbagian agar chunking mengikuti batas section. Setelah menambah file, panggil endpoint `POST /api/assistant/reindex` atau klik tombol "Indeks ulang" di halaman `/asisten`; indeks vektor akan dibangun ulang otomatis.

Sumber katalog destinasi dan paket wisata juga ditambahkan secara dinamis dari repository aplikasi, sehingga perubahan data destinasi/paket melalui CRUD akan memicu indeks ulang otomatis pada pertanyaan berikutnya.
