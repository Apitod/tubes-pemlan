# JelajahNusantara — Sistem Informasi Pariwisata

**Tugas Final Praktikum Pemrograman Lanjutan — Kelompok 7**

- Razan Muhammad Dhirgham Aswani — 60900124037
- Ummul Qadriyah Muchtiali

Tema: **Sistem Informasi Pariwisata** — pengelolaan destinasi, paket wisata, pemesanan,
ulasan dengan AI evaluator, monitoring real-time WebSocket, dashboard, laporan, CSR/SSR,
audit log, serta modul Java SOLID.

## Cara Menjalankan

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn backend.main:app --reload --port 8000
```

Buka `http://127.0.0.1:8000` (dashboard) dan `http://127.0.0.1:8000/docs` (Swagger UI).

Modul Java:

```bash
cd java-module
mkdir -p out
javac -d out $(find src -name "*.java")
java -cp out Main
```

## Konfigurasi Environment

- Salin `.env.example` menjadi `.env`, lalu isi `SECRET_TOKEN`.
- `.env` dilindungi `.gitignore` dan tidak di-commit.
- Halaman `/config` hanya menampilkan token dalam bentuk masked (`****2026`).

## Struktur Folder

```
Tubes/
├── backend/
│   ├── presentation/routes.py       # halaman web (presentation layer)
│   ├── business_logic/service.py    # aturan bisnis
│   ├── business_logic/exceptions.py # custom exception
│   ├── data_access/repository.py    # data access layer (in-memory)
│   ├── api/routes.py, schemas.py    # REST API + validasi Pydantic
│   ├── ai_evaluator/                # Materi 7 (interface, schema, mock)
│   ├── retry_fallback/              # Materi 8 (retry, logger JSON, demo)
│   ├── audit_log/tracker.py         # Materi 1 (namedtuple, Counter, defaultdict, set)
│   ├── websocket/manager.py         # Materi 9 (connection manager + server push 5s)
│   ├── templates/base.html          # template halaman
│   ├── config.py                    # pembacaan .env dengan python-dotenv
│   └── main.py                      # entrypoint FastAPI + middleware audit
├── frontend/css/style.css, js/app.js
├── java-module/src/                 # Materi 2 & 3 (SOLID Java)
├── logs/application.json            # structured log retry/fallback
├── docs/                            # dokumentasi, output uji, Lighthouse, panduan
├── screenshots/                     # bukti screenshot 10 materi
├── .env.example, .env, .gitignore
├── requirements.txt
└── README.md
```

## Penerapan 10 Materi Praktikum

| Materi | Implementasi | Bukti |
|---|---|---|
| 1. Python Immutable & Log Tracker | `LogEntry` namedtuple; `ILogTracker`; `MemoryLogTracker` (Counter, defaultdict, set); middleware audit di `main.py`; halaman `/activity` & `/api/audit-log` | `screenshots/15_activity_audit_log.png` |
| 2. Java SOLID SRP, OCP, LSP | `BookingProcessor`, `BookingReportPrinter`, `BookingStorage`; `ITaxCalculator` dengan `DomesticTax`, `MemberTax`, `PromoTax` | `screenshots/17_java_output.png` |
| 3. Lima Prinsip SOLID | SRP, OCP, LSP, ISP (`IReportGenerator`, `IDataExporter`), DIP (`INotificationService`, constructor injection di `BookingService`) | `java-module/src/`, `output.txt` |
| 4. Git & Environment | Branch `feat/audit-log`, merge `--no-ff`, tag `v1.0.0`, `.gitignore`, `.env.example`, `.env` lokal | `screenshots/18_git_history.png` |
| 5. Layered Architecture & Error Handling | `presentation/`, `business_logic/`, `data_access/`; `ValidationError`, `OverCapacityError`, `NotFoundError`; error UI | `screenshots/06_domain_error_destination.png`, `07_overcapacity_error.png` |
| 6. REST API & Pydantic | `POST/GET /api/packages`, `POST/GET /api/bookings`, validasi Pydantic, UUID token, 201/200/422 | `screenshots/13_swagger_docs.png`, `20_api_curl_test.png` |
| 7. AI Evaluator | `GradingSummary` Pydantic, `IAIEvaluator`, `MockAIEvaluator`, `EvaluationService` | `screenshots/08_reviews_ai.png` |
| 8. Retry & Fallback | `call_with_retry` exponential backoff (maks 3 retry), `FallbackEvaluator`, JSON log `logs/application.json` | `screenshots/19_retry_fallback_log.png` |
| 9. WebSocket | `/ws/monitoring`, online count, timestamp, broadcast pesan, server push tiap 5 detik, halaman `/monitoring` | `screenshots/14_monitoring_websocket.png` |
| 10. CSR & SSR + Lighthouse | `/csr` fetch API + loading/error; `/ssr` server-rendered; audit Lighthouse Fast 3G | `screenshots/11_csr.png`, `12_ssr.png`, `16_lighthouse_*.png`, `docs/lighthouse/` |

## Dokumentasi Endpoint API

| Method | Endpoint | Deskripsi |
|---|---|---|
| GET | `/api/destinations` | Daftar destinasi (simulasi delay 0,4 detik untuk CSR) |
| POST | `/api/packages` | Tambah paket wisata (201 Created) |
| GET | `/api/packages` | Daftar paket wisata (200 OK) |
| POST | `/api/bookings` | Daftar pemesanan; menghasilkan token UUID (201 Created) |
| GET | `/api/bookings` | Daftar pemesanan (200 OK) |
| POST | `/api/evaluate-review` | Evaluasi ulasan dengan AI (201 Created) |
| GET | `/api/reviews` | Daftar hasil evaluasi ulasan |
| GET | `/api/audit-log` | Ringkasan audit log (total, status, endpoint, IP unik) |
| GET | `/api/config` | Konfigurasi aman (SECRET_TOKEN masked) |
| GET | `/api/demo-error` | Simulasi error 500 untuk audit log |

## Hasil Audit Lighthouse (Fast 3G)

| Metrik | CSR `/csr` | SSR `/ssr` |
|---|---|---|
| Performance Score | 98 | 100 |
| First Contentful Paint (FCP) | 0,9 s | 0,9 s |
| Largest Contentful Paint (LCP) | 2,3 s | 0,9 s |
| Speed Index | 0,9 s | 1,2 s |
| Cumulative Layout Shift | 0 | 0 |

Analisis: SSR mengirim data dan gambar destinasi langsung di HTML awal sehingga LCP jauh lebih cepat (0,9 s vs 2,3 s) dan skor sempurna. CSR punya HTML awal lebih ringan (Speed Index 0,9 s), tetapi kartu destinasi baru muncul setelah `fetch()` selesai sehingga LCP tertunda.

Laporan lengkap: `docs/lighthouse/csr.report.html`, `docs/lighthouse/ssr.report.html`.

## Dokumentasi Lengkap

- `docs/PANDUAN_DETAIL_DAN_ANALOGI.md` — penjelasan detail setiap materi + analogi + persiapan oral defense.
- `docs/LAPORAN_TUBES_PEMLAN.docx` / `.pdf` — laporan dokumentasi dengan screenshot seluruh materi.
- `docs/retry_demo_output.txt`, `docs/api_test_output.txt`, `docs/git_output.txt` — log pengujian.

## Aset Antarmuka

- Foto destinasi: Wikimedia Commons (Lake Toba, Borobudur, Kuta Beach, Mount Bromo), dikompresi ke WebP.
- Tipografi: Geist dan Geist Mono (self-hosted di `frontend/fonts/`).
- Ikon navigasi memakai nomor indeks dan penanda teks, tanpa library ikon eksternal.

## Asisten Wisata Nusantara (RAG) — Fitur Kecerdasan Buatan

Halaman `/asisten` adalah chatbot pariwisata berbasis **Retrieval-Augmented Generation (RAG)** yang memadukan dokumen pengetahuan pariwisata dengan katalog destinasi/paket wisata terbaru.

**Alur RAG:**
1. Pertanyaan pengguna di-embed dengan `text-embedding-3-small` (OpenCode Go API).
2. Retrieval hybrid: cosine similarity embedding + skor leksikal keyword terhadap 27 potongan dokumen (dokumen `backend/assistant/knowledge/` + katalog dinamis destinasi/paket).
3. Konteks teratas dan data paket terkait dikirim ke model `glm-5.3-fast` melalui OpenCode Go API (`https://opencode.ai/inference/go/v1/chat/completions`).
4. Jawaban wajib menyertakan sitasi `[S1]`, `[S2]`, dst.; UI menampilkan kutipan sumber, skor relevansi, dan kartu paket wisata terkait.
5. Jika API gagal/timeout, sistem memakai fallback ekstraktif dari dokumen; jika skor relevansi di bawah ambang batas, asisten menjawab bahwa informasi tidak tersedia (anti-halusinasi).

**Endpoint baru:**

| Method | Endpoint | Fungsi |
|---|---|---|
| POST | `/api/assistant/ask` | Tanya asisten (`question`, `top_k`, `session_id`) → jawaban + sitasi + paket |
| GET | `/api/assistant/status` | Status indeks, jumlah dokumen/chunk, model, mode embedding |
| POST | `/api/assistant/reindex` | Bangun ulang indeks setelah menambah artikel |

**Konfigurasi `.env`:**

```
OPENCODE_GO_API_KEY=isi-api-key-opencode-go
OPENCODE_GO_BASE_URL=https://opencode.ai/inference/go
OPENCODE_GO_MODEL=glm-5.3-fast
OPENCODE_GO_EMBED_MODEL=text-embedding-3-small
```

Tanpa `OPENCODE_GO_API_KEY`, asisten tetap berjalan dalam mode fallback ekstraktif (lexical retrieval + jawaban dari dokumen).

**Menambah artikel pariwisata:** letakkan file `.md` atau `.txt` di `backend/assistant/knowledge/` (gunakan `#` untuk judul dan `##` untuk subbagian), lalu tekan tombol **Indeks ulang dokumen** di halaman `/asisten` atau panggil `POST /api/assistant/reindex`. File berawalan `_` tidak diindeks.
