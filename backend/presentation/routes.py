"""Presentation Layer — halaman web server-rendered."""
import html
from pathlib import Path
from fastapi import APIRouter, Form, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from backend.business_logic.exceptions import DomainError
from backend.business_logic.service import CATEGORIES
from backend.config import APP_NAME, masked_secret

BASE_DIR = Path(__file__).resolve().parent.parent.parent
BASE_HTML = (BASE_DIR / "backend" / "templates" / "base.html").read_text(encoding="utf-8")


def render_page(title: str, body: str, script: str = "") -> HTMLResponse:
    page = (BASE_HTML.replace("{{title}}", html.escape(title))
            .replace("{{body}}", body).replace("{{script}}", script))
    return HTMLResponse(page)


def e(v) -> str:
    return html.escape(str(v))


def money(v) -> str:
    return "Rp " + f"{int(v):,}".replace(",", ".")


def create_web_router(service, tracker) -> APIRouter:
    router = APIRouter()

    @router.get("/", response_class=HTMLResponse)
    def dashboard():
        s = service.dashboard_stats()
        cards = f"""
        <div class="cards">
          <div class="card"><div class="label">Destinasi</div><div class="value">{s['total_destinasi']}</div></div>
          <div class="card"><div class="label">Paket Wisata</div><div class="value">{s['total_paket']}</div></div>
          <div class="card"><div class="label">Pemesanan</div><div class="value">{s['total_pemesanan']}</div></div>
          <div class="card"><div class="label">Pendapatan</div><div class="value">{money(s['total_pendapatan'])}</div></div>
          <div class="card"><div class="label">Rata-rata Rating</div><div class="value">{s['avg_rating']}</div></div>
        </div>"""
        rows = "".join(f"<tr><td>{e(d['name'])}</td><td>{e(d['category'])}</td><td>{e(d['location'])}</td><td>{d['rating']}</td></tr>" for d in s["top_destinations"])
        bookings = "".join(f"<tr><td>{e(b['customer_name'])}</td><td>#{b['package_id']}</td><td>{b['participants']}</td><td>{money(b['total_price'])}</td></tr>" for b in s["recent_bookings"]) or "<tr><td colspan='4'>Belum ada</td></tr>"
        history = "".join(f"<li>{e(h['time'])} — <b>{e(h['action'])}</b>: {e(h['detail'])}</li>" for h in s["history"]) or "<li>Belum ada aktivitas</li>"
        body = f"""<h1>Dashboard Sistem Informasi Pariwisata</h1>
        <p class="muted">{APP_NAME} — pengelolaan destinasi, paket wisata, pemesanan, ulasan, dan monitoring.</p>
        {cards}
        <div class="grid-2">
          <div><h2>Top Destinasi</h2><table><tr><th>Destinasi</th><th>Kategori</th><th>Lokasi</th><th>Rating</th></tr>{rows}</table></div>
          <div><h2>Pemesanan Terbaru</h2><table><tr><th>Pemesan</th><th>Paket</th><th>Peserta</th><th>Total</th></tr>{bookings}</table></div>
        </div>
        <h2>Riwayat Aktivitas Terbaru</h2><ul>{history}</ul>"""
        return render_page("Dashboard", body)

    @router.get("/destinations", response_class=HTMLResponse)
    def destinations_list(request: Request, msg: str = ""):
        items = service.list_destinations()
        rows = "".join(
            f"<tr><td>{d['id']}</td><td><a href='/destinations/{d['id']}'>{e(d['name'])}</a></td><td>{e(d['category'])}</td>"
            f"<td>{e(d['location'])}</td><td>{money(d['ticket_price'])}</td><td>{d['rating']}</td>"
            f"<td><a class='btn' href='/destinations/{d['id']}/edit'>Ubah</a> "
            f"<form method='post' action='/destinations/{d['id']}/delete' style='display:inline' onsubmit='return confirmDelete()'>"
            f"<button class='btn-danger'>Hapus</button></form></td></tr>" for d in items)
        body = f"""<h1>Manajemen Destinasi</h1>
        <a class='btn' href='/destinations/new'>+ Tambah Destinasi</a>
        <p class="muted">{e(msg)}</p>
        <table><tr><th>ID</th><th>Nama</th><th>Kategori</th><th>Lokasi</th><th>Tiket</th><th>Rating</th><th>Aksi</th></tr>{rows}</table>"""
        return render_page("Destinasi", body)

    @router.get("/destinations/new", response_class=HTMLResponse)
    def destination_new(error: str = ""):
        return render_page("Tambah Destinasi", _destination_form(None, error, "/destinations"))

    @router.post("/destinations")
    def destination_create(name: str = Form(...), category: str = Form(...), location: str = Form(""),
                           description: str = Form(""), ticket_price: float = Form(0),
                           capacity: int = Form(1), rating: float = Form(0)):
        try:
            service.create_destination(locals())
            return RedirectResponse("/destinations?msg=Destinasi+berhasil+ditambahkan", status_code=303)
        except DomainError as exc:
            return render_page("Tambah Destinasi", _destination_form(None, str(exc), "/destinations"))

    @router.get("/destinations/{did}", response_class=HTMLResponse)
    def destination_detail(did: int):
        try:
            d = service.get_destination(did)
        except DomainError as exc:
            return render_page("Detail Destinasi", f"<div class='error'>{e(str(exc))}</div>")
        return render_page(f"Detail {d['name']}", f"""<h1>{e(d['name'])}</h1>
        <div class="card"><p><b>Kategori:</b> {e(d['category'])}</p><p><b>Lokasi:</b> {e(d['location'])}</p>
        <p><b>Deskripsi:</b> {e(d['description'])}</p><p><b>Harga Tiket:</b> {money(d['ticket_price'])}</p>
        <p><b>Kapasitas:</b> {d['capacity']}</p><p><b>Rating:</b> {d['rating']}</p></div>
        <a class="btn" href="/destinations">Kembali</a>""")

    @router.get("/destinations/{did}/edit", response_class=HTMLResponse)
    def destination_edit(did: int):
        try:
            d = service.get_destination(did)
        except DomainError as exc:
            return render_page("Ubah Destinasi", f"<div class='error'>{e(str(exc))}</div>")
        return render_page("Ubah Destinasi", _destination_form(d, "", f"/destinations/{did}/update"))

    @router.post("/destinations/{did}/update")
    def destination_update(did: int, name: str = Form(...), category: str = Form(...), location: str = Form(""),
                           description: str = Form(""), ticket_price: float = Form(0),
                           capacity: int = Form(1), rating: float = Form(0)):
        try:
            service.update_destination(did, locals())
            return RedirectResponse("/destinations?msg=Destinasi+berhasil+diubah", status_code=303)
        except DomainError as exc:
            return render_page("Ubah Destinasi", _destination_form({"id": did, "name": name, "category": category,
                "location": location, "description": description, "ticket_price": ticket_price,
                "capacity": capacity, "rating": rating}, str(exc), f"/destinations/{did}/update"))

    @router.post("/destinations/{did}/delete")
    def destination_delete(did: int):
        try:
            service.delete_destination(did)
            return RedirectResponse("/destinations?msg=Destinasi+berhasil+dihapus", status_code=303)
        except DomainError as exc:
            return RedirectResponse(f"/destinations?msg={str(exc).replace(' ', '+')}", status_code=303)

    @router.get("/packages", response_class=HTMLResponse)
    def packages_page(error: str = ""):
        pkgs = service.list_packages(); dests = service.list_destinations()
        rows = "".join(f"<tr><td>{p['id']}</td><td>{e(p['name'])}</td><td>{e(next((d['name'] for d in dests if d['id']==p['destination_id']), '-'))}</td>"
                       f"<td>{p['duration_days']} hari</td><td>{money(p['price'])}</td><td>{p['capacity']}</td>"
                       f"<td><form method='post' action='/packages/{p['id']}/delete' style='display:inline' onsubmit='return confirmDelete()'>"
                       f"<button class='btn-danger'>Hapus</button></form></td></tr>" for p in pkgs)
        options = "".join(f"<option value='{d['id']}'>{e(d['name'])}</option>" for d in dests)
        body = f"""<h1>Paket Wisata</h1>
        {'<div class="error">'+e(error)+'</div>' if error else ''}
        <form method="post" action="/packages">
          <div class="grid-2">
            <div><label>Nama Paket</label><input name="name" required></div>
            <div><label>Destinasi</label><select name="destination_id">{options}</select></div>
            <div><label>Durasi (hari)</label><input type="number" name="duration_days" value="2" min="1" max="30"></div>
            <div><label>Harga</label><input type="number" name="price" value="500000" min="1"></div>
            <div><label>Kapasitas</label><input type="number" name="capacity" value="10" min="1" max="100"></div>
            <div><label>Deskripsi</label><input name="description"></div>
          </div>
          <button>Tambah Paket</button>
        </form>
        <table><tr><th>ID</th><th>Nama</th><th>Destinasi</th><th>Durasi</th><th>Harga</th><th>Kapasitas</th><th>Aksi</th></tr>{rows}</table>"""
        return render_page("Paket Wisata", body)

    @router.post("/packages")
    def package_create(name: str = Form(...), destination_id: int = Form(...), duration_days: int = Form(1),
                       price: float = Form(0), capacity: int = Form(1), description: str = Form("")):
        try:
            service.create_package(locals())
            return RedirectResponse("/packages", status_code=303)
        except DomainError as exc:
            return packages_page(str(exc))

    @router.post("/packages/{pid}/delete")
    def package_delete(pid: int):
        service.repo.delete_package(pid)
        return RedirectResponse("/packages", status_code=303)

    @router.get("/bookings", response_class=HTMLResponse)
    def bookings_page(error: str = ""):
        pkgs = service.list_packages(); bookings = service.list_bookings()
        opts = "".join(f"<option value='{p['id']}'>{e(p['name'])} — {money(p['price'])}</option>" for p in pkgs)
        rows = "".join(f"<tr><td>{b['id']}</td><td>{e(b['customer_name'])}</td><td>{e(b['email'])}</td><td>#{b['package_id']}</td>"
                       f"<td>{b['participants']}</td><td>{e(b['visit_date'])}</td><td>{money(b['total_price'])}</td><td><small>{e(b['token'][:8])}…</small></td></tr>" for b in bookings)
        body = f"""<h1>Pemesanan Paket Wisata</h1>
        {'<div class="error">'+e(error)+'</div>' if error else ''}
        <form method="post" action="/bookings">
          <div class="grid-2">
            <div><label>Paket</label><select name="package_id">{opts}</select></div>
            <div><label>Nama Pemesan</label><input name="customer_name" required minlength="3"></div>
            <div><label>Email</label><input type="email" name="email" required></div>
            <div><label>Jumlah Peserta</label><input type="number" name="participants" value="1" min="1" max="50"></div>
            <div><label>Tanggal Kunjungan</label><input type="date" name="visit_date" value="2027-01-10" required></div>
          </div><button>Pesan Sekarang</button>
        </form>
        <table><tr><th>ID</th><th>Pemesan</th><th>Email</th><th>Paket</th><th>Peserta</th><th>Tanggal</th><th>Total</th><th>Token</th></tr>{rows}</table>"""
        return render_page("Pemesanan", body)

    @router.post("/bookings")
    def booking_create(package_id: int = Form(...), customer_name: str = Form(...), email: str = Form(...),
                       participants: int = Form(...), visit_date: str = Form(...)):
        try:
            service.create_booking(locals())
            return RedirectResponse("/bookings", status_code=303)
        except DomainError as exc:
            return bookings_page(str(exc))

    @router.get("/reviews", response_class=HTMLResponse)
    def reviews_page():
        reviews = service.list_reviews()
        rows = "".join(f"<tr><td>{e(r['customer_name'])}</td><td>{r['rating']}</td><td>{e(r['text'])}</td><td><b>{r['grade']}</b></td><td>{r['similarity_score']}</td><td>{e(r['notes'])}</td></tr>" for r in reviews) or "<tr><td colspan='6'>Belum ada ulasan dievaluasi</td></tr>"
        body = f"""<h1>Ulasan & AI Evaluator</h1>
        <form method="post" action="/reviews">
          <label>Nama Pengulas</label><input name="customer_name" required minlength="3">
          <label>Rating (1-5)</label><input type="number" name="rating" min="1" max="5" value="5">
          <label>Ulasan</label><textarea name="text" required minlength="10" placeholder="Tulis pengalaman wisata..."></textarea>
          <button>Evaluasi Ulasan</button>
        </form>
        <p class="muted">Evaluasi memakai MockAIEvaluator + retry exponential backoff + fallback lokal. Hasil divalidasi Pydantic GradingSummary.</p>
        <table><tr><th>Nama</th><th>Rating</th><th>Ulasan</th><th>Grade</th><th>Score</th><th>Catatan</th></tr>{rows}</table>"""
        return render_page("Ulasan AI", body)

    @router.post("/reviews", response_class=HTMLResponse)
    def review_create(customer_name: str = Form(...), rating: int = Form(...), text: str = Form(...)):
        try:
            service.evaluate_review(customer_name, rating, text)
            return RedirectResponse("/reviews", status_code=303)
        except DomainError as exc:
            return render_page("Ulasan AI", f"<div class='error'>{e(str(exc))}</div><a class='btn' href='/reviews'>Kembali</a>")

    @router.get("/reports", response_class=HTMLResponse)
    def reports():
        data = service.report_data()
        rows = "".join(f"<tr><td>{e(name)}</td><td>{v['bookings']}</td><td>{v['participants']}</td><td>{money(v['revenue'])}</td></tr>" for name, v in data["by_package"].items()) or "<tr><td colspan='4'>Belum ada data</td></tr>"
        b_rows = "".join(f"<tr><td>{b['id']}</td><td>{e(b['customer_name'])}</td><td>{e(b['package_name'])}</td><td>{b['participants']}</td><td>{money(b['total_price'])}</td></tr>" for b in data["bookings"])
        body = f"""<h1>Laporan & Ringkasan Data</h1>
        <div class="cards"><div class="card"><div class="label">Total Pemesanan</div><div class="value">{len(data['bookings'])}</div></div>
        <div class="card"><div class="label">Rata-rata Skor Evaluasi AI</div><div class="value">{data['avg_evaluation']}</div></div>
        <div class="card"><div class="label">Jumlah Ulasan Terevaluasi</div><div class="value">{len(data['reviews'])}</div></div></div>
        <h2>Rekap per Paket</h2><table><tr><th>Paket</th><th>Pemesanan</th><th>Peserta</th><th>Pendapatan</th></tr>{rows}</table>
        <h2>Daftar Pemesanan</h2><table><tr><th>ID</th><th>Pemesan</th><th>Paket</th><th>Peserta</th><th>Total</th></tr>{b_rows}</table>"""
        return render_page("Laporan", body)

    @router.get("/activity", response_class=HTMLResponse)
    def activity():
        snap = tracker.snapshot()
        freq = "".join(f"<tr><td>{code}</td><td>{count}</td><td>{e(', '.join(snap['endpoints_by_status'].get(code, [])[-10:]))}</td></tr>" for code, count in sorted(snap["frequency_by_status"].items()))
        hist = "".join(f"<li>{e(h['time'])} — <b>{e(h['action'])}</b>: {e(h['detail'])}</li>" for h in service.history[::-1]) or "<li>Belum ada</li>"
        body = f"""<h1>Riwayat Aktivitas & Audit Log</h1>
        <div class="cards">
          <div class="card"><div class="label">Total Request</div><div class="value">{snap['total_requests']}</div></div>
          <div class="card"><div class="label">Alamat IP Unik</div><div class="value">{snap['unique_ips']}</div></div>
        </div>
        <h2>Frekuensi Status Code</h2>
        <table><tr><th>Status</th><th>Jumlah</th><th>Contoh Endpoint</th></tr>{freq}</table>
        <h2>Riwayat Aktivitas Bisnis</h2><ul>{hist}</ul>"""
        return render_page("Aktivitas", body)

    @router.get("/config", response_class=HTMLResponse)
    def config_page():
        body = f"""<h1>Konfigurasi Sistem</h1>
        <div class="card"><p><b>APP_NAME:</b> {APP_NAME}</p>
        <p><b>SECRET_TOKEN:</b> {e(masked_secret())} (nilai rahasia tidak ditampilkan)</p>
        <p><b>Status:</b> <span class="pill">.env lokal terbaca</span></p>
        <p class="muted">File .env tidak di-commit ke Git; hanya .env.example yang disertakan di repository.</p></div>"""
        return render_page("Konfigurasi", body)

    @router.get("/monitoring", response_class=HTMLResponse)
    def monitoring_page():
        body = """<h1>Monitoring Real-Time (WebSocket)</h1>
        <div class="cards"><div class="card"><div class="label">Pengguna Online</div><div class="value" id="online">0</div></div>
        <div class="card"><div class="label">Status Koneksi</div><div class="value" id="status" style="font-size:1rem">Menghubungkan...</div></div></div>
        <form id="chat-form" onsubmit="return sendMessage(event)">
          <label>Kirim Pesan / Aktivitas</label>
          <input id="message" placeholder="Contoh: Paket Bromo baru saja dipesan" autocomplete="off">
          <button>Kirim</button>
        </form>
        <h2>Riwayat Pesan & Server Push (setiap 5 detik)</h2>
        <div id="log-box"></div>"""
        script = """<script>
        const logBox = document.getElementById('log-box');
        function addLog(text) {
          const p = document.createElement('div'); p.textContent = text; logBox.appendChild(p); logBox.scrollTop = logBox.scrollHeight;
        }
        const proto = location.protocol === 'https:' ? 'wss:' : 'ws:';
        const ws = new WebSocket(proto + '//' + location.host + '/ws/monitoring');
        ws.onopen = () => { document.getElementById('status').textContent = 'Terhubung'; };
        ws.onclose = () => { document.getElementById('status').textContent = 'Terputus'; };
        ws.onerror = () => { document.getElementById('status').textContent = 'Error'; };
        ws.onmessage = (event) => {
          const data = JSON.parse(event.data);
          if (data.online !== undefined) document.getElementById('online').textContent = data.online;
          if (data.type === 'server_push') addLog(`[${data.timestamp}] SERVER PUSH: ${data.message} (online: ${data.online})`);
          else addLog(`[${data.timestamp || ''}] ${data.message || data.type}`);
        };
        function sendMessage(ev) {
          ev.preventDefault();
          const input = document.getElementById('message');
          if (!input.value.trim()) return false;
          ws.send(JSON.stringify({message: input.value.trim()}));
          input.value = ''; return false;
        }
        </script>"""
        return render_page("Monitoring", body, script)

    @router.get("/csr", response_class=HTMLResponse)
    def csr_page():
        body = """<h1>Katalog Destinasi — CSR</h1>
        <p class="muted">Data diambil melalui JavaScript fetch('/api/destinations') setelah HTML awal dimuat.</p>
        <p id="loading" class="warning">Memuat data destinasi dari API...</p>
        <div id="error" class="error" style="display:none"></div>
        <div id="list" class="cards"></div>"""
        script = """<script>
        const list = document.getElementById('list');
        const loading = document.getElementById('loading');
        const errBox = document.getElementById('error');
        fetch('/api/destinations')
          .then(r => { if (!r.ok) throw new Error('HTTP ' + r.status); return r.json(); })
          .then(res => {
            loading.style.display = 'none';
            res.data.forEach(d => {
              const card = document.createElement('div');
              card.className = 'card';
              card.innerHTML = `<div class="label">${d.category} • ${d.location}</div>
                <h2 style="margin:6px 0">${d.name}</h2>
                <p>${d.description}</p><p><b>Rating:</b> ${d.rating}</p>`;
              list.appendChild(card);
            });
          })
          .catch(err => {
            loading.style.display = 'none';
            errBox.style.display = 'block';
            errBox.textContent = 'Gagal memuat data: ' + err.message;
          });
        </script>"""
        return render_page("CSR", body, script)

    @router.get("/ssr", response_class=HTMLResponse)
    async def ssr_page():
        import asyncio
        await asyncio.sleep(0.4)
        items = service.list_destinations()
        cards = "".join(
            f"<div class='card'><div class='label'>{e(d['category'])} • {e(d['location'])}</div>"
            f"<h2 style='margin:6px 0'>{e(d['name'])}</h2><p>{e(d['description'])}</p>"
            f"<p><b>Rating:</b> {d['rating']}</p></div>" for d in items)
        body = f"""<h1>Katalog Destinasi — SSR</h1>
        <p class="muted">HTML lengkap beserta data disusun di server sebelum dikirim ke browser.</p>
        <div class="cards">{cards}</div>"""
        return render_page("SSR", body)

    return router


def _destination_form(d: dict | None, error: str, action: str) -> str:
    d = d or {"name": "", "category": "Alam", "location": "", "description": "", "ticket_price": 0, "capacity": 100, "rating": 4.5}
    selected = "".join(f"<option {'selected' if d.get('category')==c else ''}>{c}</option>" for c in sorted(CATEGORIES))
    err = f"<div class='error'>{e(error)}</div>" if error else ""
    return f"""<h1>{'Ubah' if d.get('id') else 'Tambah'} Destinasi</h1>{err}
    <form method="post" action="{action}">
      <label>Nama Destinasi (min. 3 karakter)</label><input name="name" value="{e(d.get('name',''))}" required>
      <label>Kategori</label><select name="category">{selected}</select>
      <label>Lokasi</label><input name="location" value="{e(d.get('location',''))}">
      <label>Deskripsi</label><textarea name="description">{e(d.get('description',''))}</textarea>
      <label>Harga Tiket</label><input type="number" name="ticket_price" value="{d.get('ticket_price',0)}" min="0">
      <label>Kapasitas</label><input type="number" name="capacity" value="{d.get('capacity',100)}" min="1">
      <label>Rating (0-5)</label><input type="number" step="0.1" name="rating" value="{d.get('rating',4.5)}" min="0" max="5">
      <button>Simpan</button>
    </form>"""
