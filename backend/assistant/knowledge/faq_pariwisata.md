# FAQ dan Panduan Wisata

## Cara Memesan Paket Wisata

Pengguna dapat memesan paket melalui halaman Pemesanan atau endpoint POST /api/bookings. Data yang diperlukan adalah paket wisata, nama pemesan, email, jumlah peserta, dan tanggal kunjungan. Sistem akan memeriksa kapasitas paket; jika jumlah peserta melebihi sisa kursi, sistem menolak pemesanan dengan pesan kapasitas tidak cukup. Pemesanan yang berhasil mendapat token UUID dan total harga sudah termasuk pajak 5%.

## Aturan Validasi Pemesanan dan Destinasi

Nama destinasi, nama paket, dan nama pemesan minimal 3 karakter. Email pemesan harus valid. Jumlah peserta minimal 1 dan maksimal 50 dalam satu pemesanan. Rating destinasi berada pada skala 0 sampai 5, harga tiket tidak boleh negatif, dan kapasitas destinasi minimal 1. Destinasi yang masih dipakai paket wisata tidak dapat dihapus.

## Ulasan dan Evaluasi AI

Pengunjung dapat menulis ulasan dengan rating 1 sampai 5 dan teks minimal 10 karakter. Sistem menilai ulasan dengan AI evaluator dan menghasilkan grade A sampai D, skor kemiripan 0 sampai 1, serta catatan evaluasi. Evaluasi ulasan membantu pengelola memahami kualitas pengalaman wisatawan.

## Etika dan Keselamatan Wisata

Wisatawan disarankan menghormati adat istiadat masyarakat setempat, menjaga kebersihan dengan tidak membuang sampah sembarangan, mematuhi aturan pengelola destinasi, serta mengikuti arahan pemandu atau petugas. Di destinasi alam seperti Gunung Bromo dan Pantai Kuta, perhatikan kondisi cuaca, keselamatan diri, dan rambu-rambu yang tersedia. Di kawasan cagar budaya seperti Candi Borobudur, pengunjung harus menjaga kelestarian bangunan dan tidak merusak relief maupun stupa.

## Waktu Berkunjung dan Perlengkapan

Danau Toba dan Candi Borobudur paling nyaman dikunjungi pagi hari saat udara sejuk dan cahaya matahari bagus untuk fotografi. Pantai Kuta paling menarik pada sore hari menjelang matahari terbenam. Gunung Bromo paling populer saat matahari terbit dini hari sehingga membutuhkan jaket tebal dan masker. Sebaiknya wisatawan memeriksa prakiraan cuaca, membawa air minum, alas kaki nyaman, dan perlengkapan pribadi secukupnya.

## Informasi Harga dan Anggaran

Harga tiket masuk destinasi pada katalog aplikasi: Danau Toba Rp 50.000, Candi Borobudur Rp 50.000, Pantai Kuta gratis (Rp 0), dan Gunung Bromo Rp 35.000. Harga paket wisata: Paket Danau Toba 3H2M Rp 1.850.000 per peserta, Paket Borobudur Sunrise Rp 950.000 per peserta, dan Paket Bromo Adventure Rp 1.250.000 per peserta. Sebagai gambaran, anggaran 2 juta rupiah cukup untuk satu peserta Paket Borobudur Sunrise atau Paket Danau Toba 3H2M, sedangkan Paket Bromo Adventure juga masih berada di bawah anggaran 2 juta rupiah.
