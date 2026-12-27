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

DEST_IMAGES = {
    1: "/static/assets/toba.webp",
    2: "/static/assets/borobudur.webp",
    3: "/static/assets/kuta.webp",
    4: "/static/assets/bromo.webp",
}

NAV_GROUPS = [
    ("Operasional", [
        ("Dashboard", "/", "dashboard", "01"),
        ("Destinasi", "/destinations", "destinations", "02"),
        ("Paket wisata", "/packages", "packages", "03"),
        ("Pemesanan", "/bookings", "bookings", "04"),
        ("Ulasan AI", "/reviews", "reviews", "05"),
    ]),
    ("Kecerdasan Buatan", [
        ("Asisten wisata", "/asisten", "assistant", "AI"),
    ]),
    ("Pemantauan", [
        ("Monitoring", "/monitoring", "monitoring", "06"),
        ("Laporan", "/reports", "reports", "07"),
        ("Aktivitas", "/activity", "activity", "08"),
    ]),
    ("Sistem", [
        ("CSR", "/csr", "csr", "09"),
        ("SSR", "/ssr", "ssr", "10"),
        ("Konfigurasi", "/config", "config", "11"),
        ("API Docs", "/docs", "docs", "12"),
    ]),
]

PAGE_LABELS = {
    "dashboard": "Dashboard", "destinations": "Destinasi", "packages": "Paket wisata",
    "bookings": "Pemesanan", "reviews": "Ulasan AI", "assistant": "Asisten Wisata",
    "monitoring": "Monitoring", "reports": "Laporan", "activity": "Aktivitas",
    "csr": "CSR", "ssr": "SSR", "config": "Konfigurasi", "docs": "API Docs",
}


def _render_nav(active: str) -> str:
    groups = []
    for label, items in NAV_GROUPS:
        links = []
        for text, href, key, idx in items:
            cls = "nav-link active" if key == active else "nav-link"
            aria = ' aria-current="page"' if key == active else ""
            links.append(
                f'<a class="{cls}" href="{href}"{aria}>'
                f'<span>{text}</span><span class="nav-idx">{idx}</span></a>'
            )
        groups.append(f'<div class="nav-group">{label}</div>' + "".join(links))
    return '<nav aria-label="Navigasi utama">' + "".join(groups) + "</nav>"


def render_page(title: str, body: str, script: str = "", active: str = "dashboard") -> HTMLResponse:
    label = PAGE_LABELS.get(active, title)
    crumb = f"JelajahNusantara / <strong>{html.escape(label)}</strong>"
    page = (BASE_HTML.replace("{{title}}", html.escape(title))
            .replace("{{nav}}", _render_nav(active))
            .replace("{{crumb}}", crumb)
            .replace("{{body}}", body).replace("{{script}}", script))
    return HTMLResponse(page)


def e(v) -> str:
    return html.escape(str(v))


def money(v) -> str:
    return "Rp " + f"{int(v):,}".replace(",", ".")


def dest_media(d: dict, loading: str = "lazy", cls: str = "") -> str:
    img = DEST_IMAGES.get(d.get("id"))
    if img:
        return (f'<div class="dest-media {cls}"><img src="{img}" alt="Pemandangan {e(d["name"])}" '
                f'width="900" height="600" loading="{loading}">'
                f'<span class="dest-cat">{e(d["category"])}</span></div>')
    initial = e((d.get("name") or "?")[:1].upper())
    return (f'<div class="dest-media fallback {cls}"><span>{initial}</span>'
            f'<span class="dest-cat">{e(d["category"])}</span></div>')


def detail_media(d: dict) -> str:
    img = DEST_IMAGES.get(d.get("id"))
    if img:
        return (f'<div class="detail-media"><img src="{img}" alt="Pemandangan {e(d["name"])}" '
                f'width="900" height="600" fetchpriority="high"></div>')
    initial = e((d.get("name") or "?")[:1].upper())
    return (f'<div class="detail-media" style="display:grid;place-items:center;background:var(--accent-soft);'
            f'color:var(--accent);font-family:var(--font-mono);font-size:2.4rem">{initial}</div>')


def dest_card(d: dict, loading: str = "lazy") -> str:
    return (f'<article class="dest-card">{dest_media(d, loading)}'
            f'<div class="dest-body"><div class="dest-meta"><span>{e(d["location"])}</span>'
            f'<span class="rating">★ {d["rating"]}</span></div>'
            f'<h2>{e(d["name"])}</h2><p>{e(d["description"])}</p>'
            f'<a class="text-link" href="/destinations/{d["id"]}">Detail destinasi →</a></div></article>')


def destination_thumb(d: dict) -> str:
    img = DEST_IMAGES.get(d.get("id"))
    if img:
        return f'<img class="thumb" src="{img}" alt="" width="48" height="36" loading="lazy">'
    initial = e((d.get("name") or "?")[:1].upper())
    return (f'<span class="thumb" style="display:grid;place-items:center;background:var(--accent-soft);'
            f'color:var(--accent);font-family:var(--font-mono);font-weight:600">{initial}</span>')


def status_tag(code: int) -> str:
    cls = "tag" if 200 <= code < 400 else "tag tag-outline"
    return f'<span class="{cls}">{code}</span>'


def create_web_router(service, tracker) -> APIRouter:
    router = APIRouter()

    @router.get("/", response_class=HTMLResponse)
    def dashboard():
        s = service.dashboard_stats()
        stat_band = f"""
        <section class="stat-band" aria-label="Ringkasan sistem">
          <div class="stat stat-primary">
            <span class="stat-label">Total pendapatan</span>
            <span class="stat-value">{money(s['total_pendapatan'])}</span>
            <span class="stat-note">{s['total_pemesanan']} pemesanan tercatat</span>
          </div>
          <div class="stat"><span class="stat-label">Destinasi</span><span class="stat-value">{s['total_destinasi']}</span><span class="stat-note">objek wisata</span></div>
          <div class="stat"><span class="stat-label">Paket wisata</span><span class="stat-value">{s['total_paket']}</span><span class="stat-note">paket aktif</span></div>
          <div class="stat"><span class="stat-label">Pemesanan</span><span class="stat-value">{s['total_pemesanan']}</span><span class="stat-note">transaksi</span></div>
          <div class="stat"><span class="stat-label">Rating rata-rata</span><span class="stat-value">{s['avg_rating']}</span><span class="stat-note">dari 5.0</span></div>
        </section>"""
        pkg_names = {p["id"]: p["name"] for p in service.list_packages()}
        bookings = "".join(
            f"<tr><td>{e(b['customer_name'])}</td><td>{e(pkg_names.get(b['package_id'], '#' + str(b['package_id'])))}</td>"
            f"<td class='t-right'>{b['participants']}</td><td class='t-right'>{money(b['total_price'])}</td></tr>"
            for b in s["recent_bookings"]) or "<tr><td colspan='4' class='empty'>Belum ada pemesanan.</td></tr>"
        history = "".join(
            f"<li><div class='tl-time'>{e(h['time'])}</div>"
            f"<div class='tl-body'><strong>{e(h['action'])}</strong> — {e(h['detail'])}</div></li>"
            for h in s["history"]) or "<li><div class='tl-body'>Belum ada aktivitas bisnis.</div></li>"
        featured = "".join(dest_card(d) for d in s["top_destinations"])
        body = f"""
        <section class="hero">
          <div class="hero-copy">
            <p class="eyebrow">Sistem Informasi Pariwisata</p>
            <h1>Destinasi tertata, pengalaman terjual.</h1>
            <p class="lede">Satu meja kerja untuk mengelola destinasi, paket, pemesanan, dan ulasan wisata Nusantara.</p>
            <div class="hero-actions">
              <a class="btn" href="/destinations">Kelola destinasi</a>
              <a class="btn btn-ghost" href="/csr">Lihat katalog</a>
            </div>
          </div>
          <figure class="hero-visual">
            <img src="/static/assets/toba.webp" alt="Danau Toba dan perbukitan hijau" width="900" height="600" fetchpriority="high">
            <figcaption class="hero-caption"><strong>Danau Toba</strong><span>Sumatera Utara · ★ 4,8</span></figcaption>
          </figure>
        </section>
        {stat_band}
        <div class="split">
          <section class="panel">
            <div class="panel-head"><h2>Pemesanan terbaru</h2><a class="text-link" href="/bookings">Kelola →</a></div>
            <div class="table-wrap"><table class="data">
              <thead><tr><th>Pemesan</th><th>Paket</th><th class="t-right">Peserta</th><th class="t-right">Total</th></tr></thead>
              <tbody>{bookings}</tbody>
            </table></div>
          </section>
          <section class="panel">
            <div class="panel-head"><h2>Aktivitas terbaru</h2><a class="text-link" href="/activity">Semua →</a></div>
            <ul class="timeline">{history}</ul>
          </section>
        </div>
        <section style="margin-top:34px">
          <div class="section-title"><h2>Destinasi pilihan</h2><a href="/destinations">Semua destinasi →</a></div>
          <div class="dest-grid">{featured}</div>
        </section>"""
        return render_page("Dashboard", body, active="dashboard")

    @router.get("/destinations", response_class=HTMLResponse)
    def destinations_list(request: Request, msg: str = ""):
        items = service.list_destinations()
        notice = ""
        if msg:
            is_error = any(k in msg.lower() for k in ("tidak", "masih", "gagal", "minimal"))
            cls = "alert-error" if is_error else "alert-success"
            notice = f'<div class="alert {cls}" role="status">{e(msg)}</div>'
        rows = "".join(
            f"<tr><td><div class='name-cell'>{destination_thumb(d)}"
            f"<a href='/destinations/{d['id']}'>{e(d['name'])}</a></div>"
            f"<div class='muted' style='font-size:.78rem;margin-left:58px'>{e(d['location'])}</div></td>"
            f"<td><span class='tag'>{e(d['category'])}</span></td>"
            f"<td class='t-right'>{money(d['ticket_price'])}</td>"
            f"<td class='t-right'>{d['capacity']}</td>"
            f"<td class='t-right'>★ {d['rating']}</td>"
            f"<td><div class='t-actions'><a class='btn btn-ghost btn-sm' href='/destinations/{d['id']}/edit'>Ubah</a>"
            f"<form method='post' action='/destinations/{d['id']}/delete' onsubmit='return confirmDelete()'>"
            f"<button class='btn btn-danger btn-sm' type='submit'>Hapus</button></form></div></td></tr>"
            for d in items) or "<tr><td colspan='6' class='empty'>Belum ada destinasi. Tambahkan destinasi pertama.</td></tr>"
        body = f"""
        <div class="page-head">
          <div><h1>Destinasi</h1><p class="page-sub">Kelola data objek wisata, harga tiket, kapasitas, dan rating.</p></div>
          <a class="btn" href="/destinations/new">+ Tambah destinasi</a>
        </div>
        {notice}
        <section class="panel panel-flush">
          <div class="table-wrap"><table class="data">
            <thead><tr><th>Destinasi</th><th>Kategori</th><th class="t-right">Tiket</th><th class="t-right">Kapasitas</th><th class="t-right">Rating</th><th>Aksi</th></tr></thead>
            <tbody>{rows}</tbody>
          </table></div>
        </section>"""
        return render_page("Destinasi", body, active="destinations")

    @router.get("/destinations/new", response_class=HTMLResponse)
    def destination_new(error: str = ""):
        body = f"""
        <div class="page-head">
          <div><h1>Tambah destinasi</h1><p class="page-sub">Lengkapi data objek wisata. Nama minimal 3 karakter.</p></div>
          <a class="btn btn-ghost" href="/destinations">Kembali</a>
        </div>
        {_destination_form(None, error, "/destinations")}"""
        return render_page("Tambah Destinasi", body, active="destinations")

    @router.post("/destinations")
    def destination_create(name: str = Form(...), category: str = Form(...), location: str = Form(""),
                           description: str = Form(""), ticket_price: float = Form(0),
                           capacity: int = Form(1), rating: float = Form(0)):
        try:
            service.create_destination(locals())
            return RedirectResponse("/destinations?msg=Destinasi+berhasil+ditambahkan", status_code=303)
        except DomainError as exc:
            body = f"""
            <div class="page-head"><div><h1>Tambah destinasi</h1>
            <p class="page-sub">Lengkapi data objek wisata. Nama minimal 3 karakter.</p></div>
            <a class="btn btn-ghost" href="/destinations">Kembali</a></div>
            {_destination_form(None, str(exc), "/destinations")}"""
            return render_page("Tambah Destinasi", body, active="destinations")

    @router.get("/destinations/{did}", response_class=HTMLResponse)
    def destination_detail(did: int):
        try:
            d = service.get_destination(did)
        except DomainError as exc:
            body = f"""<div class="page-head"><div><h1>Detail destinasi</h1></div></div>
            <div class="alert alert-error">{e(str(exc))}</div>
            <a class="btn btn-ghost" href="/destinations">Kembali ke daftar</a>"""
            return render_page("Detail Destinasi", body, active="destinations")
        media = detail_media(d)
        body = f"""
        <div class="page-head">
          <div><a class="text-link" href="/destinations">← Semua destinasi</a></div>
          <a class="btn btn-ghost btn-sm" href="/destinations/{d['id']}/edit">Ubah destinasi</a>
        </div>
        <div class="detail-grid">
          {media}
          <div class="detail-body">
            <span class="tag">{e(d['category'])}</span>
            <h1>{e(d['name'])}</h1>
            <p class="detail-desc">{e(d['description'])}</p>
            <dl class="kv-list">
              <div><dt>Lokasi</dt><dd>{e(d['location'])}</dd></div>
              <div><dt>Harga tiket</dt><dd>{money(d['ticket_price'])}</dd></div>
              <div><dt>Kapasitas</dt><dd>{d['capacity']} pengunjung</dd></div>
              <div><dt>Rating</dt><dd>★ {d['rating']} / 5.0</dd></div>
            </dl>
            <a class="btn" href="/packages">Lihat paket wisata</a>
          </div>
        </div>"""
        return render_page(f"Detail {d['name']}", body, active="destinations")

    @router.get("/destinations/{did}/edit", response_class=HTMLResponse)
    def destination_edit(did: int):
        try:
            d = service.get_destination(did)
        except DomainError as exc:
            body = f"""<div class="page-head"><div><h1>Ubah destinasi</h1></div></div>
            <div class="alert alert-error">{e(str(exc))}</div>
            <a class="btn btn-ghost" href="/destinations">Kembali</a>"""
            return render_page("Ubah Destinasi", body, active="destinations")
        body = f"""
        <div class="page-head">
          <div><h1>Ubah destinasi</h1><p class="page-sub">{e(d['name'])}</p></div>
          <a class="btn btn-ghost" href="/destinations">Kembali</a>
        </div>
        {_destination_form(d, "", f"/destinations/{did}/update")}"""
        return render_page("Ubah Destinasi", body, active="destinations")

    @router.post("/destinations/{did}/update")
    def destination_update(did: int, name: str = Form(...), category: str = Form(...), location: str = Form(""),
                           description: str = Form(""), ticket_price: float = Form(0),
                           capacity: int = Form(1), rating: float = Form(0)):
        try:
            service.update_destination(did, locals())
            return RedirectResponse("/destinations?msg=Destinasi+berhasil+diubah", status_code=303)
        except DomainError as exc:
            body = f"""
            <div class="page-head"><div><h1>Ubah destinasi</h1></div>
            <a class="btn btn-ghost" href="/destinations">Kembali</a></div>
            {_destination_form({"id": did, "name": name, "category": category,
                "location": location, "description": description, "ticket_price": ticket_price,
                "capacity": capacity, "rating": rating}, str(exc), f"/destinations/{did}/update")}"""
            return render_page("Ubah Destinasi", body, active="destinations")

    @router.post("/destinations/{did}/delete")
    def destination_delete(did: int):
        try:
            service.delete_destination(did)
            return RedirectResponse("/destinations?msg=Destinasi+berhasil+dihapus", status_code=303)
        except DomainError as exc:
            return RedirectResponse(f"/destinations?msg={str(exc).replace(' ', '+')}", status_code=303)

    @router.get("/packages", response_class=HTMLResponse)
    def packages_page(error: str = ""):
        pkgs = service.list_packages()
        dests = service.list_destinations()
        dest_names = {d["id"]: d["name"] for d in dests}
        rows = "".join(
            f"<tr><td class='t-mono'>#{p['id']}</td>"
            f"<td><div style='font-weight:550'>{e(p['name'])}</div>"
            f"<div class='muted' style='font-size:.78rem'>{e(p.get('description') or '—')}</div></td>"
            f"<td>{e(dest_names.get(p['destination_id'], '-'))}</td>"
            f"<td class='t-right'>{p['duration_days']} hari</td>"
            f"<td class='t-right'>{money(p['price'])}</td>"
            f"<td class='t-right'>{p['capacity']}</td>"
            f"<td><form method='post' action='/packages/{p['id']}/delete' onsubmit='return confirmDelete()'>"
            f"<button class='btn btn-danger btn-sm' type='submit'>Hapus</button></form></td></tr>"
            for p in pkgs) or "<tr><td colspan='7' class='empty'>Belum ada paket wisata.</td></tr>"
        options = "".join(f"<option value='{d['id']}'>{e(d['name'])}</option>" for d in dests)
        err = f'<div class="alert alert-error" role="alert">{e(error)}</div>' if error else ""
        body = f"""
        <div class="page-head">
          <div><h1>Paket wisata</h1><p class="page-sub">Susun paket per destinasi dengan durasi, harga, dan kapasitas kursi.</p></div>
        </div>
        {err}
        <div class="stack">
          <section class="panel form-panel-wide">
            <div class="panel-head"><h2>Tambah paket</h2><span class="meta">POST /api/packages</span></div>
            <form method="post" action="/packages">
              <div class="form-grid">
                <div class="field"><label for="pkg-name">Nama paket</label><input id="pkg-name" name="name" required placeholder="Contoh: Toba 3H2M"></div>
                <div class="field"><label for="pkg-dest">Destinasi</label><select id="pkg-dest" name="destination_id">{options}</select></div>
                <div class="field"><label for="pkg-days">Durasi (hari)</label><input id="pkg-days" type="number" name="duration_days" value="2" min="1" max="30"></div>
                <div class="field"><label for="pkg-price">Harga (Rp)</label><input id="pkg-price" type="number" name="price" value="500000" min="1"></div>
                <div class="field"><label for="pkg-cap">Kapasitas kursi</label><input id="pkg-cap" type="number" name="capacity" value="10" min="1" max="100"></div>
                <div class="field"><label for="pkg-desc">Deskripsi singkat</label><input id="pkg-desc" name="description" placeholder="Rute dan aktivitas utama"></div>
              </div>
              <div class="form-actions"><button class="btn" type="submit">Tambah paket</button></div>
            </form>
          </section>
          <section class="panel panel-flush">
            <div class="table-wrap"><table class="data">
              <thead><tr><th>ID</th><th>Paket</th><th>Destinasi</th><th class="t-right">Durasi</th><th class="t-right">Harga</th><th class="t-right">Kapasitas</th><th>Aksi</th></tr></thead>
              <tbody>{rows}</tbody>
            </table></div>
          </section>
        </div>"""
        return render_page("Paket Wisata", body, active="packages")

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
        pkgs = service.list_packages()
        bookings = service.list_bookings()
        pkg_names = {p["id"]: p["name"] for p in pkgs}
        opts = "".join(f"<option value='{p['id']}'>{e(p['name'])} — {money(p['price'])}</option>" for p in pkgs)
        rows = "".join(
            f"<tr><td class='t-mono'>#{b['id']}</td>"
            f"<td><div style='font-weight:550'>{e(b['customer_name'])}</div>"
            f"<div class='muted' style='font-size:.78rem'>{e(b['email'])}</div></td>"
            f"<td>{e(pkg_names.get(b['package_id'], '#' + str(b['package_id'])))}</td>"
            f"<td class='t-right'>{b['participants']}</td>"
            f"<td class='t-mono'>{e(b['visit_date'])}</td>"
            f"<td class='t-right'>{money(b['total_price'])}</td>"
            f"<td class='t-mono' title='{e(b['token'])}'>{e(b['token'][:8])}…</td></tr>"
            for b in bookings) or "<tr><td colspan='7' class='empty'>Belum ada pemesanan.</td></tr>"
        err = f'<div class="alert alert-error" role="alert">{e(error)}</div>' if error else ""
        body = f"""
        <div class="page-head">
          <div><h1>Pemesanan</h1><p class="page-sub">Pesan paket wisata. Kapasitas dicek otomatis dan setiap pemesanan mendapat token UUID.</p></div>
        </div>
        {err}
        <div class="stack">
          <section class="panel form-panel-wide">
            <div class="panel-head"><h2>Buat pemesanan</h2><span class="meta">POST /api/bookings</span></div>
            <form method="post" action="/bookings">
              <div class="form-grid">
                <div class="field"><label for="bk-pkg">Paket wisata</label><select id="bk-pkg" name="package_id">{opts}</select></div>
                <div class="field"><label for="bk-name">Nama pemesan</label><input id="bk-name" name="customer_name" required minlength="3" placeholder="Nama lengkap"></div>
                <div class="field"><label for="bk-email">Email</label><input id="bk-email" type="email" name="email" required placeholder="nama@email.com"></div>
                <div class="field"><label for="bk-qty">Jumlah peserta</label><input id="bk-qty" type="number" name="participants" value="1" min="1" max="50"></div>
                <div class="field"><label for="bk-date">Tanggal kunjungan</label><input id="bk-date" type="date" name="visit_date" value="2027-01-10" required></div>
              </div>
              <div class="form-actions"><button class="btn" type="submit">Buat pemesanan</button>
              <span class="muted" style="font-size:.8rem">Pajak 5% dihitung pada total.</span></div>
            </form>
          </section>
          <section class="panel panel-flush">
            <div class="table-wrap"><table class="data">
              <thead><tr><th>ID</th><th>Pemesan</th><th>Paket</th><th class="t-right">Peserta</th><th>Tanggal</th><th class="t-right">Total</th><th>Token</th></tr></thead>
              <tbody>{rows}</tbody>
            </table></div>
          </section>
        </div>"""
        return render_page("Pemesanan", body, active="bookings")

    @router.post("/bookings")
    def booking_create(package_id: int = Form(...), customer_name: str = Form(...), email: str = Form(...),
                       participants: int = Form(...), visit_date: str = Form(...)):
        try:
            service.create_booking(locals())
            return RedirectResponse("/bookings", status_code=303)
        except DomainError as exc:
            return bookings_page(str(exc))

    def reviews_page(error: str = "", form: dict | None = None):
        form = form or {}
        reviews = service.list_reviews()
        items = "".join(
            f"<article class='review-item'><span class='grade grade-{e(r['grade'])}'>{e(r['grade'])}</span>"
            f"<div><div class='review-name'>{e(r['customer_name'])} "
            f"<span class='muted' style='font-weight:400;font-size:.78rem'>· rating {r['rating']}/5</span></div>"
            f"<p class='review-text'>{e(r['text'])}</p><p class='review-notes'>{e(r['notes'])}</p></div>"
            f"<div class='review-score'>skor {r['similarity_score']}</div></article>"
            for r in reviews) or "<div class='empty'>Belum ada ulasan dievaluasi. Kirim ulasan pertama di samping.</div>"
        err = f'<div class="alert alert-error" role="alert">{e(error)}</div>' if error else ""
        body = f"""
        <div class="page-head">
          <div><h1>Ulasan &amp; AI evaluator</h1><p class="page-sub">Setiap ulasan dinilai otomatis: grade A–D, skor kemiripan 0–1, dan catatan evaluasi.</p></div>
        </div>
        {err}
        <div class="split">
          <section class="panel">
            <div class="panel-head"><h2>Kirim ulasan</h2><span class="meta">POST /api/evaluate-review</span></div>
            <form method="post" action="/reviews">
              <div class="form-grid">
                <div class="field"><label for="rv-name">Nama pengulas</label><input id="rv-name" name="customer_name" required minlength="3" value="{e(form.get('customer_name',''))}" placeholder="Nama lengkap"></div>
                <div class="field"><label for="rv-rating">Rating (1–5)</label><input id="rv-rating" type="number" name="rating" min="1" max="5" value="{e(form.get('rating', 5))}"></div>
                <div class="field span-2"><label for="rv-text">Ulasan</label><textarea id="rv-text" name="text" required minlength="10" placeholder="Ceritakan pengalaman wisata...">{e(form.get('text',''))}</textarea></div>
              </div>
              <div class="form-actions"><button class="btn" type="submit">Evaluasi ulasan</button></div>
            </form>
          </section>
          <aside class="panel">
            <div class="panel-head"><h2>Cara kerja penilaian</h2></div>
            <ul class="timeline">
              <li><div class="tl-time">Langkah 01</div><div class="tl-body"><strong>MockAIEvaluator</strong> menghitung kata positif dan negatif pada ulasan.</div></li>
              <li><div class="tl-time">Langkah 02</div><div class="tl-body"><strong>GradingSummary</strong> memvalidasi grade, skor 0–1, dan catatan dengan Pydantic.</div></li>
              <li><div class="tl-time">Langkah 03</div><div class="tl-body"><strong>Retry backoff</strong> mencoba ulang maksimal 3 kali dengan jeda 0,2 → 0,4 → 0,8 detik.</div></li>
              <li><div class="tl-time">Langkah 04</div><div class="tl-body"><strong>Fallback lokal</strong> aktif bila layanan AI tetap gagal, lalu dicatat ke log JSON.</div></li>
            </ul>
          </aside>
        </div>
        <section class="panel" style="margin-top:22px">
          <div class="panel-head"><h2>Hasil evaluasi</h2><span class="meta">{len(reviews)} ulasan</span></div>
          <div class="review-list">{items}</div>
        </section>"""
        return render_page("Ulasan AI", body, active="reviews")

    @router.get("/reviews", response_class=HTMLResponse)
    def reviews_get():
        return reviews_page()

    @router.post("/reviews", response_class=HTMLResponse)
    def review_create(customer_name: str = Form(...), rating: int = Form(...), text: str = Form(...)):
        try:
            service.evaluate_review(customer_name, rating, text)
            return RedirectResponse("/reviews", status_code=303)
        except DomainError as exc:
            return reviews_page(str(exc), {"customer_name": customer_name, "rating": rating, "text": text})

    @router.get("/reports", response_class=HTMLResponse)
    def reports():
        data = service.report_data()
        rows = "".join(
            f"<tr><td>{e(name)}</td><td class='t-right'>{v['bookings']}</td>"
            f"<td class='t-right'>{v['participants']}</td><td class='t-right'>{money(v['revenue'])}</td></tr>"
            for name, v in data["by_package"].items()) or "<tr><td colspan='4' class='empty'>Belum ada data pemesanan.</td></tr>"
        b_rows = "".join(
            f"<tr><td class='t-mono'>#{b['id']}</td><td>{e(b['customer_name'])}</td><td>{e(b['package_name'])}</td>"
            f"<td class='t-right'>{b['participants']}</td><td class='t-right'>{money(b['total_price'])}</td></tr>"
            for b in data["bookings"]) or "<tr><td colspan='5' class='empty'>Belum ada pemesanan.</td></tr>"
        body = f"""
        <div class="page-head">
          <div><h1>Laporan</h1><p class="page-sub">Rekap pemesanan, pendapatan per paket, dan hasil evaluasi ulasan AI.</p></div>
        </div>
        <section class="stat-band" style="grid-template-columns:1.4fr 1fr 1fr">
          <div class="stat stat-primary"><span class="stat-label">Total pemesanan</span><span class="stat-value">{len(data['bookings'])}</span><span class="stat-note">transaksi tercatat</span></div>
          <div class="stat"><span class="stat-label">Rata-rata skor evaluasi AI</span><span class="stat-value">{data['avg_evaluation']}</span><span class="stat-note">skala 0–1</span></div>
          <div class="stat"><span class="stat-label">Ulasan terevaluasi</span><span class="stat-value">{len(data['reviews'])}</span><span class="stat-note">ulasan pengunjung</span></div>
        </section>
        <div class="stack">
          <section class="panel">
            <div class="panel-head"><h2>Rekap per paket</h2></div>
            <div class="table-wrap"><table class="data">
              <thead><tr><th>Paket</th><th class="t-right">Pemesanan</th><th class="t-right">Peserta</th><th class="t-right">Pendapatan</th></tr></thead>
              <tbody>{rows}</tbody>
            </table></div>
          </section>
          <section class="panel">
            <div class="panel-head"><h2>Daftar pemesanan</h2><span class="meta">{len(data['bookings'])} baris</span></div>
            <div class="table-wrap"><table class="data">
              <thead><tr><th>ID</th><th>Pemesan</th><th>Paket</th><th class="t-right">Peserta</th><th class="t-right">Total</th></tr></thead>
              <tbody>{b_rows}</tbody>
            </table></div>
          </section>
        </div>"""
        return render_page("Laporan", body, active="reports")

    @router.get("/activity", response_class=HTMLResponse)
    def activity():
        snap = tracker.snapshot()
        freq = "".join(
            f"<tr><td>{status_tag(code)}</td><td class='t-right'>{count}</td>"
            f"<td class='t-mono' style='font-size:.76rem'>{e(', '.join(snap['endpoints_by_status'].get(code, [])[-10:]))}</td></tr>"
            for code, count in sorted(snap["frequency_by_status"].items())
        ) or "<tr><td colspan='3' class='empty'>Belum ada request tercatat.</td></tr>"
        hist = "".join(
            f"<li><div class='tl-time'>{e(h['time'])}</div>"
            f"<div class='tl-body'><strong>{e(h['action'])}</strong> — {e(h['detail'])}</div></li>"
            for h in service.history[::-1]) or "<li><div class='tl-body'>Belum ada aktivitas bisnis.</div></li>"
        body = f"""
        <div class="page-head">
          <div><h1>Aktivitas &amp; audit log</h1><p class="page-sub">Setiap request dicatat immutable lewat namedtuple, lalu diringkas dengan Counter, defaultdict, dan set.</p></div>
        </div>
        <section class="stat-band" style="grid-template-columns:1.4fr 1fr">
          <div class="stat stat-primary"><span class="stat-label">Total request</span><span class="stat-value">{snap['total_requests']}</span><span class="stat-note">sejak server dijalankan</span></div>
          <div class="stat"><span class="stat-label">Alamat IP unik</span><span class="stat-value">{snap['unique_ips']}</span><span class="stat-note">dari himpunan set</span></div>
        </section>
        <div class="split">
          <section class="panel">
            <div class="panel-head"><h2>Frekuensi status code</h2><span class="meta">Counter</span></div>
            <div class="table-wrap"><table class="data">
              <thead><tr><th>Status</th><th class="t-right">Jumlah</th><th>Contoh endpoint</th></tr></thead>
              <tbody>{freq}</tbody>
            </table></div>
          </section>
          <section class="panel">
            <div class="panel-head"><h2>Riwayat aktivitas bisnis</h2><span class="meta">{len(service.history)} aksi</span></div>
            <ul class="timeline">{hist}</ul>
          </section>
        </div>"""
        return render_page("Aktivitas", body, active="activity")

    @router.get("/config", response_class=HTMLResponse)
    def config_page():
        masked = e(masked_secret())
        body = f"""
        <div class="page-head">
          <div><h1>Konfigurasi sistem</h1><p class="page-sub">Nilai rahasia dibaca dari <code>.env</code> lokal dan hanya ditampilkan dalam bentuk masked.</p></div>
        </div>
        <section class="panel" style="max-width:780px">
          <dl class="kv-rows">
            <div class="kv-row"><dt>APP_NAME</dt><dd>{APP_NAME}</dd></div>
            <div class="kv-row"><dt>SECRET_TOKEN</dt><dd><span class="mono">{masked}</span> <span class="pill" style="margin-left:8px">masked</span></dd></div>
            <div class="kv-row"><dt>Status</dt><dd><span class="pill">.env lokal terbaca</span></dd></div>
            <div class="kv-row"><dt>Keamanan</dt><dd>File <code>.env</code> dilindungi <code>.gitignore</code>; hanya <code>.env.example</code> yang masuk repository.</dd></div>
            <div class="kv-row"><dt>Library</dt><dd><code>python-dotenv</code> membaca environment saat aplikasi dimulai.</dd></div>
          </dl>
        </section>"""
        return render_page("Konfigurasi", body, active="config")

    @router.get("/monitoring", response_class=HTMLResponse)
    def monitoring_page():
        body = """
        <div class="page-head">
          <div><h1>Monitoring real-time</h1><p class="page-sub">Koneksi WebSocket persisten: jumlah pengguna online, pesan antar klien, dan server push setiap 5 detik.</p></div>
          <span class="tag">/ws/monitoring</span>
        </div>
        <div class="monitor-grid">
          <section class="panel stack" style="gap:16px">
            <div>
              <div class="monitor-stat"><span class="label">Pengguna online</span><span class="value" id="online">0</span></div>
              <div class="monitor-stat"><span class="label">Status koneksi</span>
                <span class="status-line" id="status"><span class="dot"></span><span id="status-text">Menghubungkan...</span></span>
              </div>
            </div>
            <form id="chat-form" onsubmit="return sendMessage(event)">
              <div class="field">
                <label for="message">Kirim pesan / aktivitas</label>
                <input id="message" placeholder="Contoh: Paket Bromo baru saja dipesan" autocomplete="off">
                <span class="hint">Pesan disiarkan ke semua klien yang terhubung.</span>
              </div>
              <div class="form-actions"><button class="btn" type="submit">Kirim pesan</button></div>
            </form>
          </section>
          <section class="panel">
            <div class="log-head"><h2>Riwayat pesan &amp; server push</h2><span>interval 5 detik</span></div>
            <div id="log-box" class="log-box" aria-live="polite"></div>
          </section>
        </div>"""
        script = """<script>
        const logBox = document.getElementById('log-box');
        function addLog(text, cls) {
          const p = document.createElement('div');
          p.className = 'log-line ' + (cls || '');
          p.textContent = text;
          logBox.appendChild(p);
          logBox.scrollTop = logBox.scrollHeight;
        }
        addLog('Menunggu koneksi WebSocket...', '');
        const proto = location.protocol === 'https:' ? 'wss:' : 'ws:';
        const ws = new WebSocket(proto + '//' + location.host + '/ws/monitoring');
        ws.onopen = () => {
          const s = document.getElementById('status');
          s.classList.add('ok'); s.classList.remove('err');
          document.getElementById('status-text').textContent = 'Terhubung';
        };
        ws.onclose = () => {
          const s = document.getElementById('status');
          s.classList.remove('ok'); s.classList.add('err');
          document.getElementById('status-text').textContent = 'Terputus';
        };
        ws.onerror = () => {
          const s = document.getElementById('status');
          s.classList.remove('ok'); s.classList.add('err');
          document.getElementById('status-text').textContent = 'Error';
        };
        ws.onmessage = (event) => {
          const data = JSON.parse(event.data);
          if (data.online !== undefined) document.getElementById('online').textContent = data.online;
          if (data.type === 'server_push') {
            addLog(`[${data.timestamp}] SERVER PUSH: ${data.message} (online: ${data.online})`, 'push');
          } else {
            addLog(`[${data.timestamp || ''}] ${data.message || data.type}`, data.type === 'chat' ? 'msg' : '');
          }
        };
        function sendMessage(ev) {
          ev.preventDefault();
          const input = document.getElementById('message');
          if (!input.value.trim()) return false;
          ws.send(JSON.stringify({message: input.value.trim()}));
          input.value = '';
          return false;
        }
        </script>"""
        return render_page("Monitoring", body, script, active="monitoring")

    @router.get("/asisten", response_class=HTMLResponse)
    def assistant_page():
        body = """
        <div class="page-head assistant-head">
          <div>
            <p class="eyebrow">Retrieval-Augmented Generation</p>
            <h1>Asisten Wisata Nusantara</h1>
            <p class="page-sub">Tanyakan destinasi, paket, harga tiket, atau tips perjalanan. Setiap jawaban disertai sitasi sumber dan katalog paket terkait.</p>
          </div>
          <div class="assistant-status-pill" id="assistant-status-pill">
            <span class="live-dot" aria-hidden="true"></span>
            <span id="assistant-model-label">Menyiapkan indeks…</span>
          </div>
        </div>
        <div class="assistant-layout">
          <section class="assistant-chat-panel" aria-label="Percakapan asisten">
            <div class="chat-head">
              <div class="chat-agent">
                <span class="agent-mark" aria-hidden="true">AN</span>
                <div>
                  <strong>Asisten Wisata</strong>
                  <span id="chat-subtitle">Siap menjawab dari dokumen pariwisata</span>
                </div>
              </div>
              <button type="button" class="btn btn-ghost btn-sm" id="new-chat-btn">Percakapan baru</button>
            </div>
            <div id="chat-messages" class="chat-messages" aria-live="polite">
              <article class="msg msg-assistant welcome-msg" data-welcome>
                <div class="msg-avatar" aria-hidden="true">AN</div>
                <div class="msg-body">
                  <div class="msg-meta"><strong>Asisten Wisata</strong><span>RAG · sitasi sumber</span></div>
                  <div class="msg-content">
                    <p>Halo! Saya bantu menjelajahi destinasi dan paket wisata Nusantara berdasarkan dokumen yang tersedia. Coba tanyakan salah satu topik berikut:</p>
                    <div class="suggestions">
                      <button type="button" class="suggestion" data-question="Rekomendasi wisata budaya di Jawa Tengah budget 2 juta">Rekomendasi wisata budaya di Jawa Tengah budget 2 juta</button>
                      <button type="button" class="suggestion" data-question="Ceritakan daya tarik Danau Toba dan berapa harga tiketnya">Ceritakan daya tarik Danau Toba dan berapa harga tiketnya</button>
                      <button type="button" class="suggestion" data-question="Kapan waktu terbaik ke Gunung Bromo?">Kapan waktu terbaik ke Gunung Bromo?</button>
                      <button type="button" class="suggestion" data-question="Paket wisata apa yang cocok untuk keluarga dengan budget 2 juta?">Paket wisata apa yang cocok untuk keluarga dengan budget 2 juta?</button>
                    </div>
                  </div>
                </div>
              </article>
            </div>
            <div id="chat-error" class="alert alert-error chat-error" role="alert" style="display:none"></div>
            <form id="chat-form" class="chat-composer">
              <label class="sr-only" for="chat-input">Tulis pertanyaan</label>
              <textarea id="chat-input" rows="1" maxlength="1000" placeholder="Tanyakan destinasi, paket wisata, atau tips perjalanan…" autocomplete="off"></textarea>
              <button type="submit" class="btn chat-send" id="chat-send">Tanya</button>
              <div class="composer-hint"><span>Enter untuk kirim · Shift+Enter baris baru</span><span id="char-count">0/1000</span></div>
            </form>
          </section>
          <aside class="assistant-side" aria-label="Informasi pengetahuan asisten">
            <section class="panel side-panel">
              <div class="panel-head"><h2>Pengetahuan aktif</h2><span class="meta" id="index-mode">—</span></div>
              <div class="side-stats">
                <div><span>Dokumen</span><strong id="doc-count">—</strong></div>
                <div><span>Potongan teks</span><strong id="chunk-count">—</strong></div>
                <div><span>Model jawaban</span><strong id="llm-model" class="mono-small">—</strong></div>
                <div><span>Model embedding</span><strong id="embed-model" class="mono-small">—</strong></div>
              </div>
              <button type="button" class="btn btn-ghost btn-sm side-reindex" id="reindex-btn">Indeks ulang dokumen</button>
              <div id="reindex-note" class="muted side-note">Indeks dibangun dari dokumen di folder knowledge dan katalog destinasi/paket terbaru.</div>
              <div id="doc-list" class="doc-list"></div>
            </section>
            <section class="panel side-panel">
              <div class="panel-head"><h2>Cara asisten menjawab</h2><span class="meta">RAG</span></div>
              <ol class="rag-steps">
                <li><span>01</span><div><strong>Retrieve</strong> Cari potongan dokumen paling relevan dengan embedding + keyword.</div></li>
                <li><span>02</span><div><strong>Augment</strong> Gabungkan konteks dokumen dan data katalog paket terbaru.</div></li>
                <li><span>03</span><div><strong>Generate</strong> Model OpenCode Go menyusun jawaban dari konteks.</div></li>
                <li><span>04</span><div><strong>Cite</strong> Tampilkan sitasi [S1], [S2], dan paket wisata terkait.</div></li>
              </ol>
            </section>
          </aside>
        </div>"""
        return render_page("Asisten Wisata", body,
                           '<script src="/static/js/assistant.js"></script>', active="assistant")

    @router.get("/csr", response_class=HTMLResponse)
    def csr_page():
        body = """
        <div class="page-head">
          <div><h1>Katalog destinasi</h1><p class="page-sub">Dirender di browser — HTML awal dikirim cepat, data diambil lewat <code>fetch('/api/destinations')</code>.</p></div>
          <span class="tag">CSR</span>
        </div>
        <p id="loading-label" class="muted" role="status" style="margin-bottom:12px">Memuat data destinasi...</p>
        <div id="loading" class="dest-grid" aria-hidden="true">
          <div class="dest-card skeleton-card"><div class="sk sk-media"></div><div class="dest-body"><div class="sk sk-line w40"></div><div class="sk sk-line w70"></div><div class="sk sk-line"></div></div></div>
          <div class="dest-card skeleton-card"><div class="sk sk-media"></div><div class="dest-body"><div class="sk sk-line w40"></div><div class="sk sk-line w70"></div><div class="sk sk-line"></div></div></div>
          <div class="dest-card skeleton-card"><div class="sk sk-media"></div><div class="dest-body"><div class="sk sk-line w40"></div><div class="sk sk-line w70"></div><div class="sk sk-line"></div></div></div>
          <div class="dest-card skeleton-card"><div class="sk sk-media"></div><div class="dest-body"><div class="sk sk-line w40"></div><div class="sk sk-line w70"></div><div class="sk sk-line"></div></div></div>
        </div>
        <div id="error" class="alert alert-error" style="display:none" role="alert"></div>
        <div id="list" class="dest-grid"></div>"""
        script = """<script>
        const list = document.getElementById('list');
        const loading = document.getElementById('loading');
        const loadingLabel = document.getElementById('loading-label');
        const errBox = document.getElementById('error');
        const IMG = {1:'/static/assets/toba.webp',2:'/static/assets/borobudur.webp',3:'/static/assets/kuta.webp',4:'/static/assets/bromo.webp'};
        function esc(v) {
          return String(v).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;');
        }
        function media(d) {
          if (IMG[d.id]) {
            return `<div class="dest-media"><img src="${IMG[d.id]}" alt="Pemandangan ${esc(d.name)}" width="900" height="600" loading="eager"><span class="dest-cat">${esc(d.category)}</span></div>`;
          }
          const initial = esc((d.name || '?').slice(0,1).toUpperCase());
          return `<div class="dest-media fallback"><span>${initial}</span><span class="dest-cat">${esc(d.category)}</span></div>`;
        }
        fetch('/api/destinations')
          .then(r => { if (!r.ok) throw new Error('HTTP ' + r.status); return r.json(); })
          .then(res => {
            loading.style.display = 'none';
            loadingLabel.style.display = 'none';
            res.data.forEach(d => {
              const card = document.createElement('article');
              card.className = 'dest-card';
              card.innerHTML = media(d) + `<div class="dest-body">
                <div class="dest-meta"><span>${esc(d.location)}</span><span class="rating">★ ${esc(d.rating)}</span></div>
                <h2>${esc(d.name)}</h2><p>${esc(d.description)}</p>
                <a class="text-link" href="/destinations/${d.id}">Detail destinasi →</a></div>`;
              list.appendChild(card);
            });
          })
          .catch(err => {
            loading.style.display = 'none';
            loadingLabel.style.display = 'none';
            errBox.style.display = 'block';
            errBox.textContent = 'Gagal memuat data destinasi: ' + err.message;
          });
        </script>"""
        return render_page("CSR", body, script, active="csr")

    @router.get("/ssr", response_class=HTMLResponse)
    async def ssr_page():
        import asyncio
        await asyncio.sleep(0.4)
        items = service.list_destinations()
        cards = "".join(dest_card(d, loading="eager") for d in items)
        body = f"""
        <div class="page-head">
          <div><h1>Katalog destinasi</h1><p class="page-sub">Dirender di server — HTML lengkap beserta data dikirim dalam satu respons.</p></div>
          <span class="tag">SSR</span>
        </div>
        <div id="list" class="dest-grid">{cards}</div>"""
        return render_page("SSR", body, active="ssr")

    return router


def _destination_form(d: dict | None, error: str, action: str) -> str:
    d = d or {"name": "", "category": "Alam", "location": "", "description": "", "ticket_price": 0, "capacity": 100, "rating": 4.5}
    selected = "".join(f"<option {'selected' if d.get('category') == c else ''}>{c}</option>" for c in sorted(CATEGORIES))
    err = f'<div class="alert alert-error" role="alert">{e(error)}</div>' if error else ""
    return f"""<section class="panel form-panel">
    {err}
    <form method="post" action="{action}">
      <div class="form-grid">
        <div class="field span-2"><label for="ds-name">Nama destinasi</label>
          <input id="ds-name" name="name" value="{e(d.get('name',''))}" required placeholder="Contoh: Danau Toba">
          <span class="hint">Minimal 3 karakter, divalidasi di business logic layer.</span></div>
        <div class="field"><label for="ds-cat">Kategori</label><select id="ds-cat" name="category">{selected}</select></div>
        <div class="field"><label for="ds-loc">Lokasi</label><input id="ds-loc" name="location" value="{e(d.get('location',''))}" placeholder="Provinsi / kota"></div>
        <div class="field span-2"><label for="ds-desc">Deskripsi</label>
          <textarea id="ds-desc" name="description" placeholder="Ceritakan daya tarik destinasi ini...">{e(d.get('description',''))}</textarea></div>
        <div class="field"><label for="ds-price">Harga tiket (Rp)</label><input id="ds-price" type="number" name="ticket_price" value="{d.get('ticket_price',0)}" min="0"></div>
        <div class="field"><label for="ds-cap">Kapasitas pengunjung</label><input id="ds-cap" type="number" name="capacity" value="{d.get('capacity',100)}" min="1"></div>
        <div class="field"><label for="ds-rating">Rating (0–5)</label><input id="ds-rating" type="number" step="0.1" name="rating" value="{d.get('rating',4.5)}" min="0" max="5"></div>
      </div>
      <div class="form-actions">
        <button class="btn" type="submit">Simpan destinasi</button>
        <a class="btn btn-ghost" href="/destinations">Batal</a>
      </div>
    </form>
    </section>"""
