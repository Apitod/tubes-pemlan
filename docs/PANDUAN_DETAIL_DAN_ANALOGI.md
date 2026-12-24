# Panduan Detail & Analogi — JelajahNusantara (Tugas Final Pemlan)

Dokumen ini menjelaskan **apa yang dikerjakan, kenapa, dan cara kerjanya** dengan analogi
sederhana agar mudah dipahami dan dipresentasikan saat Oral Code Defense.

---

## 1. Gambaran Besar Aplikasi

**JelajahNusantara** adalah sistem informasi pariwisata berbasis web:

- Pengguna dapat melihat dashboard statistik destinasi, paket wisata, pemesanan, dan pendapatan.
- Admin dapat **CRUD destinasi** dan paket wisata.
- Pengunjung dapat **memesan paket** (kapasitas dibatasi, dapat token UUID).
- Pengunjung dapat menulis **ulasan** yang dinilai otomatis oleh **AI Evaluator mock**.
- Sistem memiliki **audit log** setiap request (metode, endpoint, status, IP unik).
- Halaman **monitoring real-time** memakai WebSocket dan server push setiap 5 detik.
- Halaman **Laporan** merangkum pemesanan, pendapatan per paket, dan skor evaluasi AI.
- Tersedia halaman **CSR** dan **SSR** untuk perbandingan rendering + audit Lighthouse.

### Analogi keseluruhan

Bayangkan aplikasi ini seperti **kantor biro perjalanan**:

- **Data Access Layer** = gudang arsip (tempat menyimpan data destinasi, paket, pesanan).
- **Business Logic Layer** = staf yang memeriksa aturan (nama minimal 3 huruf, kursi tidak boleh
  melebihi kapasitas, pajak dihitung, token pesanan dibuat).
- **Presentation Layer** = meja resepsionis yang menampilkan brosur/formulir ke pengunjung.
- **Audit log** = buku tamu resepsionis yang mencatat siapa datang, ke mana, dan berhasil/gagal.
- **AI Evaluator** = petugas magang yang membaca ulasan lalu memberi nilai; jika petugas tidak
  hadir, **fallback** = formulir manual yang tetap diterima.

---

## 2. Cara Menjalankan Proyek

```bash
cd Tubes
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn backend.main:app --reload --port 8000
```

Buka:
- Dashboard: `http://127.0.0.1:8000/`
- Swagger: `http://127.0.0.1:8000/docs`
- Halaman materi: `/destinations`, `/packages`, `/bookings`, `/reviews`, `/monitoring`,
  `/reports`, `/activity`, `/config`, `/csr`, `/ssr`.

Modul Java:

```bash
cd java-module
mkdir -p out
javac -d out $(find src -name "*.java")
java -cp out Main
```

---

## 3. Penjelasan Materi 1 — Immutable Data Structure & Audit Log

**File:** `backend/audit_log/tracker.py`, middleware di `backend/main.py`.

Yang dibuat:
- `LogEntry = namedtuple("LogEntry", ["ip_address", "endpoint", "status_code"])`.
- Interface `ILogTracker` (abstract class `abc.ABC`) dengan `record_log()` dan
  `get_frequency_by_status()`.
- `MemoryLogTracker`:
  - `Counter` untuk frekuensi status code (200, 404, 500, dll).
  - `defaultdict(list)` untuk menyimpan daftar endpoint per status code.
  - `set` untuk alamat IP unik.
- Middleware FastAPI memanggil `tracker.record_log(...)` setiap request selesai.
- Halaman `/activity` menampilkan total request, frekuensi status, daftar endpoint, IP unik.

### Analogi
- **namedtuple** = **kuitansi cetak** yang isinya sudah tetap (IP, endpoint, status); tidak bisa
  diubah sembarangan setelah dicetak.
- **Counter** = **papan hitung turus** di pintu masuk: berapa kali 200, 404, 500 terjadi.
- **defaultdict(list)** = **rak arsip berlabel status**: laci "404" berisi daftar alamat yang gagal,
  laci "200" berisi daftar alamat sukses.
- **set** = **buku daftar tamu unik**: berapa orang berbeda yang datang (IP yang sama tidak dihitung
  dua kali).

### Kenapa?
- Immutable membuat entri log tidak berubah di tengah jalan (aman untuk audit).
- Struktur data tepat membuat perhitungan frekuensi dan pengelompokan menjadi O(1) atau cepat,
  tanpa loop berulang setiap kali menampilkan laporan.

---

## 4. Penjelasan Materi 2 & 3 — Java SOLID

**Folder:** `java-module/src/`.

### SRP (Single Responsibility Principle)
- `BookingProcessor` → hanya menghitung subtotal, pajak, total.
- `BookingReportPrinter` → hanya membuat laporan teks.
- `BookingStorage` → hanya menyimpan/mengekspor CSV.

**Analogi:** di restoran, **koki** memasak, **pramusaji** membawa pesanan, **kasir** menyimpan
struk. Kalau satu orang mengerjakan semuanya, saat satu tugas berubah yang lain ikut rusak.

### OCP (Open/Closed Principle)
- Interface `ITaxCalculator`, implementasi: `DomesticTax` (5%), `MemberTax` (2,5%), dan
  `PromoTax` (1%) sebagai implementasi **baru**.
- Menambah `PromoTax` tidak mengubah `BookingProcessor`/`BookingService`.

**Analogi:** stopkontak rumah punya bentuk standar. Mau pasang lampu, kipas, atau charger baru,
cukup colok perangkat baru — tidak perlu bongkar instalasi listrik.

### LSP (Liskov Substitution Principle)
- Semua `ITaxCalculator` bisa dipakai bergantian oleh `BookingProcessor` tanpa `instanceof`.

**Analogi:** semua mobil bisa dipakai lewat setir dan pedal yang sama; supir tidak perlu tahu
itu sedan atau pickup selama kontrak menyetirnya sama.

### ISP (Interface Segregation Principle)
- `IReportGenerator` (laporan) dipisah dari `IDataExporter` (ekspor file).
- Kelas hanya mengimplementasikan interface yang dibutuhkannya.

**Analogi:** jangan paksa tukang parkir mengurus laporan keuangan. Pisahkan pekerjaan sesuai
kebutuhan agar tidak ada kelas yang dipaksa punya method yang tidak relevan.

### DIP (Dependency Inversion Principle)
- `BookingService` bergantung pada abstraksi `ITaxCalculator`, `IReportGenerator`,
  `IDataExporter`, `INotificationService`.
- Implementasi dikirim lewat **constructor injection**.
- `INotificationService` punya dua implementasi: `EmailNotification` dan `ConsoleNotification`.

**Analogi:** televisi bergantung pada "kabel sumber" standar, bukan merek stasiun tertentu.
Mau ganti dari antena ke kabel atau streaming, televisi tetap bekerja.

---

## 5. Penjelasan Materi 4 — Git & Environment

File: `.gitignore`, `.env.example`, `.env` (lokal), `backend/config.py`.

- `.gitignore` melindungi `.venv/`, `__pycache__/`, `.env`.
- `.env.example` berisi contoh; `.env` berisi rahasia lokal `SECRET_TOKEN`.
- `backend/config.py` membaca `.env` dengan `python-dotenv`; yang ditampilkan ke publik hanya
  `masked_secret()` (misal `****2026`).
- Alur branch: `main` → `feat/audit-log` → commit fitur audit log → checkout `main` →
  `git merge --no-ff feat/audit-log` → tag `v1.0.0`.

**Analogi:** Git = **buku catatan waktu mesin ketik**. Setiap versi tersimpan; branch =
**jalur eksperimen** di salinan terpisah; merge = **menggabungkan hasil eksperimen** ke jalur
utama; tag = **stempel "Rilis Resmi v1.0.0"**. `.env` = **brankas kunci** yang tidak boleh
difotokopi ke depan umum; `.env.example` = **kotak kosong berlabel** sebagai contoh.

---

## 6. Penjelasan Materi 5 — Layered Architecture & Error Handling

**File:**
- `presentation/routes.py` — menerima request/form, menampilkan halaman.
- `business_logic/service.py` — aturan bisnis (`TourismService`).
- `business_logic/exceptions.py` — `ValidationError`, `OverCapacityError`, `NotFoundError`.
- `data_access/repository.py` — penyimpanan data (in-memory list/dict).

Aturan bisnis:
- Nama destinasi/paket/pemesan minimal 3 karakter.
- Rating 0–5; harga ≥ 0; kapasitas ≥ 1.
- Jumlah peserta tidak boleh melebihi sisa kapasitas paket → `OverCapacityError`.
- Presentation menangkap `DomainError` dan menampilkan pesan yang rapi, bukan crash.

**Analogi:** restoran:
- **Presentation** = pramusaji yang menerima pesanan pelanggan.
- **Business logic** = koki yang mengecek resep dan stok bahan.
- **Data access** = gudang bahan yang menyimpan persediaan.
- **Exception** = peluit peringatan: "stok habis" (`OverCapacityError`) atau "nama menu tidak
  valid" (`ValidationError`); pramusaji menyampaikan pesan sopan ke pelanggan.

---

## 7. Penjelasan Materi 6 — REST API & Pydantic

**File:** `backend/api/routes.py`, `backend/api/schemas.py`.

Contoh endpoint:
- `POST /api/packages` — membuat paket, status **201 Created**.
- `GET /api/packages` — daftar paket, **200 OK**.
- `POST /api/bookings` — membuat pemesanan, mengembalikan **token UUID**, status **201**.
- Request tidak valid (nama < 3, email salah, peserta 0) → **422 Unprocessable Entity**
  otomatis dari Pydantic.
- Request kapasitas berlebih → pesan domain 400.

**Analogi:** Pydantic = **satpam dengan checklist** di pintu masuk. Formulir yang belum lengkap
atau salah tulis ditolak di pintu sebelum masuk ruang data. UUID token = **nomor antrean unik**
yang diberikan setelah pendaftaran sah.

---

## 8. Penjelasan Materi 7 — AI Evaluator

**File:** `backend/ai_evaluator/`.

- Skema Pydantic `GradingSummary`: `grade` (A/B/C/D), `similarity_score` (0–1), `notes`.
- Interface `IAIEvaluator` (abstract class).
- `MockAIEvaluator`: menghitung skor dari kata positif/negatif pada ulasan, lalu memvalidasi
  hasil dengan `GradingSummary`.
- `EvaluationService`: memanggil evaluator lewat interface, bukan vendor tertentu.

**Analogi:** AI evaluator = **petugas penilai ulasan**. Ia punya **formulir penilaian standar**
(grading summary). Kalau nanti kantor mengganti petugas dengan mesin AI lain, meja layanan tidak
perlu berubah karena kontrak penilaiannya sama (interface).

---

## 9. Penjelasan Materi 8 — Retry, Exponential Backoff, Fallback

**File:** `backend/retry_fallback/retry.py`, `logger.py`, `demo.py`.

- `call_with_retry()` mencoba fungsi; jika gagal menjadwalkan retry dengan jeda bertambah:
  **0,2 s → 0,4 s → 0,8 s** (maksimal 3 retry setelah percobaan awal).
- Jika tetap gagal, `EvaluationService` memanggil `FallbackEvaluator` dan mengembalikan
  `GradingSummary` dengan catatan `[FALLBACK] ...`.
- Semua kejadian ditulis ke `logs/application.json` (timestamp, service, attempt, status, error,
  fallback).

**Analogi:** menelepon teman:
1. Telepon pertama tidak diangkat → tunggu sebentar, coba lagi.
2. Masih tidak diangkat → tunggu lebih lama, coba lagi (exponential backoff).
3. Sudah 3 kali tidak diangkat → tinggalkan pesan suara (fallback). Kegiatan tetap jalan, tidak
   macet menunggu telepon diangkat. Buku catatan panggilan = structured log JSON.

---

## 10. Penjelasan Materi 9 — WebSocket & Real-Time

**File:** `backend/websocket/manager.py`, route `/ws/monitoring`, halaman `/monitoring`.

- `ConnectionManager` menyimpan daftar klien aktif, menghitung jumlah online.
- Pesan pengguna disiarkan ke semua klien dengan timestamp dan jumlah online.
- `periodic_push()` berjalan setiap **5 detik** dan mengirim `server_push` ke semua klien.
- Halaman monitoring menampilkan status koneksi, jumlah online, riwayat pesan, dan server push.

**Analogi:** WebSocket = **papan pengumuman hidup**. Setiap orang di ruang rapat langsung melihat
pengumuman baru tanpa harus pergi ke papan; saat ada yang masuk/keluar ruangan, jumlah orang di
ruangan ikut diperbarui. Server push = pengumuman otomatis tiap 5 detik dari kantor pusat.

---

## 11. Penjelasan Materi 10 — CSR, SSR, Lighthouse

- `/csr`: HTML awal + **JavaScript fetch** ke `/api/destinations`; menampilkan "Memuat data..."
  lalu kartu destinasi; error ditangani dengan pesan gagal.
- `/ssr`: server menyusun kartu destinasi langsung di HTML; data sudah ada di respons pertama.
- Lighthouse Fast 3G: script menjalankan audit untuk `/csr` dan `/ssr`, mencatat FCP/LCP.

**Analogi:**
- **CSR** = Anda dikirim **kerangka rumah kosong** lalu dikirimi perabotan lewat kurir terpisah
  (fetch API); rumah cepat berdiri tetapi perabotan datang belakangan.
- **SSR** = **rumah sudah lengkap berisi perabotan** saat dikirim dari pabrik; pengiriman awal
  sedikit lebih berat tetapi begitu dibuka langsung lengkap.

**Hasil audit Fast 3G:**

| Metrik | CSR | SSR |
|---|---|---|
| FCP | 0,9 s | 0,9 s |
| LCP | 2,3 s | 0,9 s |
| Speed Index | 0,9 s | 1,2 s |
| Performance Score | 98 | 100 |

Analisis: FCP keduanya sama (0,9 s). SSR jauh lebih cepat pada LCP (0,9 s vs 2,3 s) karena data
dan gambar destinasi sudah ada di HTML awal; CSR baru menampilkan kartu setelah `fetch()` selesai.
CSR unggul Speed Index (0,9 s) karena HTML awalnya lebih ringan (hanya kerangka dan skeleton),
sedangkan SSR mengirim HTML lebih besar berisi seluruh kartu.

---

## 12. Persiapan Oral Code Defense

1. **Mengapa namedtuple, Counter, defaultdict, set?**
   namedtuple immutable dan terstruktur; Counter menghitung frekuensi cepat; defaultdict
   mengelompokkan endpoint per status tanpa cek key; set menjamin keunikan IP.

2. **Interface vs abstract class?**
   Interface (di Java) hanya kontrak; abstract class (abc.ABC di Python/abstract class Java)
   bisa punya method/properti bersama dan kontrak. Di Python kita memakai `abc.ABC` + `@abstractmethod`
   sebagai interface abstrak.

3. **Bagaimana SRP/OCP/LSP/ISP/DIP?**
   Lihat bagian 4; SRP di processor/printer/storage; OCP di ITaxCalculator + PromoTax; LSP semua
   implementasi tax dipakai BookingProcessor; ISP IReportGenerator vs IDataExporter; DIP
   BookingService menerima interface lewat constructor.

4. **Mengapa dependency injection?**
   Agar kelas utama tidak terikat implementasi konkret; ganti EmailNotification ↔ ConsoleNotification
   tanpa mengubah BookingService, mudah diuji (mock).

5. **Git branch/merge/tag?**
   `git checkout -b feat/audit-log` → commit → `git checkout main` → `git merge --no-ff` → `git tag v1.0.0`.

6. **Perbedaan layer?**
   Presentation input/output; business logic aturan; data access baca/tulis data.

7. **FastAPI & Pydantic validasi?**
   Pydantic memvalidasi tipe/panjang/rentang field; otomatis 422 untuk input salah; FastAPI
   mengubah model menjadi JSON response.

8. **AI Evaluator menghasilkan & memvalidasi hasil?**
   MockAIEvaluator menghitung skor dari kata positif/negatif, membuat objek `GradingSummary`;
   Pydantic memvalidasi grade A–D, similarity 0–1, notes minimal 3 karakter.

9. **Retry, exponential backoff, fallback?**
   `call_with_retry` mencoba ulang dengan delay 0.2, 0.4, 0.8 (maks 3 retry), lalu `FallbackEvaluator`
   jika semua gagal; setiap langkah masuk `logs/application.json`.

10. **WebSocket real-time?**
    Koneksi persisten; `ConnectionManager` menyimpan klien aktif, broadcast pesan, dan task
    `periodic_push` mengirim update tiap 5 detik + jumlah online.

11. **CSR vs SSR?**
    CSR render di browser via JS/fetch (loading state, error handling); SSR render di server
    (HTML lengkap dengan data).

12. **LCP & FCP?**
    FCP = waktu konten pertama dilukis; LCP = waktu elemen konten terbesar dilukis. Makin kecil
    makin cepat terlihat pengguna.

---

## 13. Alur Demo Presentasi (±5 menit)

1. Buka Dashboard → tunjukkan kartu statistik dan riwayat aktivitas.
2. Destinasi → CRUD tambah/ubah/hapus; tunjukkan halaman detail dan error validasi nama `< 3`.
3. Pemesanan → coba jumlah peserta melebihi kapasitas → `OverCapacityError` tampil rapi.
4. Ulasan AI → kirim ulasan positif → grade A; buka `docs/retry_fallback`/log JSON untuk
   menunjukkan retry & fallback.
5. Monitoring → buka halaman, kirim pesan, tunggu 5 detik untuk server push.
6. Laporan → rekap pemesanan & pendapatan.
7. CSR/SSR → buka `/csr` dan `/ssr`, bandingkan; buka `docs/lighthouse/*.report.html` dan tabel FCP/LCP.
8. Aktivitas → tunjukkan audit log: total request, status 200/404/500, endpoint, IP unik.
9. Config → tunjukkan SECRET_TOKEN masked.
10. Java → jalankan `java -cp out Main`, tunjukkan output SRP/OCP/LSP/ISP/DIP dan file CSV.
11. Git → tunjukkan `git log --graph --oneline --all --decorate`, branch, tag v1.0.0.
