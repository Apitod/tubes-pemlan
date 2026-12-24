"""Business Logic Layer — aturan bisnis pariwisata."""
from datetime import datetime
import re
import uuid
from backend.data_access.repository import InMemoryRepository
from backend.ai_evaluator.mock_evaluator import MockAIEvaluator
from backend.ai_evaluator.service import EvaluationService
from backend.business_logic.exceptions import (
    ValidationError, NotFoundError, OverCapacityError,
)
from backend.retry_fallback.logger import JsonLogWriter
from backend.config import LOG_FILE

CATEGORIES = {"Alam", "Budaya", "Bahari", "Kuliner", "Religi"}


class TourismService:
    def __init__(self, repo: InMemoryRepository | None = None, evaluator=None):
        self.repo = repo or InMemoryRepository()
        self.ai_service = EvaluationService(
            evaluator or MockAIEvaluator(), logger=JsonLogWriter(LOG_FILE)
        )
        self.history: list[dict] = []
        self._log_history("Sistem siap", "Data awal destinasi dan paket wisata dimuat")

    def _log_history(self, action: str, detail: str):
        self.history.append({
            "time": datetime.now().strftime("%H:%M:%S"),
            "action": action, "detail": detail,
        })

    def _validate_destination(self, data: dict, partial=False):
        name = (data.get("name") or "").strip()
        if not partial and len(name) < 3:
            raise ValidationError("Nama destinasi minimal 3 karakter.")
        if name and len(name) < 3:
            raise ValidationError("Nama destinasi minimal 3 karakter.")
        cat = data.get("category")
        if cat is not None and cat not in CATEGORIES:
            raise ValidationError("Kategori tidak valid.")
        try:
            price = float(data.get("ticket_price", 0))
            cap = int(data.get("capacity", 1))
            rating = float(data.get("rating", 0))
        except (TypeError, ValueError):
            raise ValidationError("Harga, kapasitas, dan rating harus berupa angka.")
        if price < 0 or cap < 1 or not (0 <= rating <= 5):
            raise ValidationError("Harga >= 0, kapasitas >= 1, rating 0-5.")
        return {
            "name": name, "category": cat,
            "location": (data.get("location") or "").strip(),
            "description": (data.get("description") or "").strip(),
            "ticket_price": price, "capacity": cap, "rating": rating,
        }

    def list_destinations(self): return self.repo.list_destinations()
    def get_destination(self, did):
        d = self.repo.get_destination(did)
        if not d: raise NotFoundError("Destinasi tidak ditemukan.")
        return d

    def create_destination(self, data):
        clean = self._validate_destination(data)
        item = self.repo.create_destination(clean)
        self._log_history("Tambah Destinasi", item["name"])
        return item

    def update_destination(self, did, data):
        self.get_destination(did)
        clean = self._validate_destination(data)
        item = self.repo.update_destination(did, clean)
        self._log_history("Ubah Destinasi", clean["name"])
        return item

    def delete_destination(self, did):
        d = self.get_destination(did)
        if any(p["destination_id"] == did for p in self.repo.packages):
            raise ValidationError("Destinasi masih dipakai paket wisata.")
        self.repo.delete_destination(did)
        self._log_history("Hapus Destinasi", d["name"])

    def list_packages(self): return self.repo.list_packages()
    def get_package(self, pid):
        p = self.repo.get_package(pid)
        if not p: raise NotFoundError("Paket tidak ditemukan.")
        return p

    def create_package(self, data):
        name = (data.get("name") or "").strip()
        if len(name) < 3: raise ValidationError("Nama paket minimal 3 karakter.")
        try:
            dest_id = int(data.get("destination_id"))
            price = float(data.get("price", 0))
            cap = int(data.get("capacity", 1))
            days = int(data.get("duration_days", 1))
        except (TypeError, ValueError):
            raise ValidationError("Data paket tidak valid.")
        self.get_destination(dest_id)
        if price <= 0 or cap < 1 or days < 1:
            raise ValidationError("Harga, kapasitas, dan durasi harus positif.")
        item = self.repo.create_package({
            "name": name, "destination_id": dest_id, "price": price,
            "capacity": cap, "duration_days": days,
            "description": (data.get("description") or "").strip(),
        })
        self._log_history("Tambah Paket", name)
        return item

    def list_bookings(self): return self.repo.list_bookings()

    def create_booking(self, data):
        name = (data.get("customer_name") or "").strip()
        if len(name) < 3: raise ValidationError("Nama pemesan minimal 3 karakter.")
        email = (data.get("email") or "").strip()
        if not re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", email):
            raise ValidationError("Format email tidak valid.")
        try:
            package_id = int(data.get("package_id"))
            participants = int(data.get("participants", 0))
        except (TypeError, ValueError):
            raise ValidationError("Paket dan jumlah peserta harus valid.")
        if participants < 1:
            raise ValidationError("Jumlah peserta minimal 1.")
        package = self.get_package(package_id)
        terpakai = sum(b["participants"] for b in self.repo.bookings if b["package_id"] == package_id)
        sisa = package["capacity"] - terpakai
        if participants > sisa:
            raise OverCapacityError(f"Kapasitas paket tidak cukup. Sisa kursi: {max(sisa,0)}.")
        total = package["price"] * participants
        tax = round(total * 0.05, 2)
        booking = self.repo.create_booking({
            "token": str(uuid.uuid4()), "package_id": package_id,
            "customer_name": name, "email": email, "participants": participants,
            "visit_date": data.get("visit_date") or "",
            "total_price": total, "tax": tax, "status": "CONFIRMED",
        })
        self._log_history("Pemesanan Baru", f"{name} - {package['name']}")
        return booking

    def list_reviews(self): return self.repo.list_reviews()

    def evaluate_review(self, customer_name: str, rating: int, text: str):
        if len((customer_name or "").strip()) < 3:
            raise ValidationError("Nama pengulas minimal 3 karakter.")
        if len((text or "").strip()) < 10:
            raise ValidationError("Ulasan minimal 10 karakter.")
        if not (1 <= int(rating) <= 5):
            raise ValidationError("Rating harus 1-5.")
        outcome = self.ai_service.evaluate_review(text)
        summary = outcome["summary"]
        review = self.repo.create_review({
            "customer_name": customer_name.strip(), "rating": int(rating), "text": text.strip(),
            "grade": summary.grade, "similarity_score": summary.similarity_score,
            "notes": summary.notes, "fallback_used": outcome["fallback_used"],
        })
        self._log_history("Evaluasi Ulasan", f"{customer_name} -> grade {summary.grade}")
        return review

    def dashboard_stats(self):
        dests = self.repo.destinations; pkgs = self.repo.packages; bookings = self.repo.bookings
        revenue = sum(b["total_price"] for b in bookings)
        avg_rating = round(sum(d["rating"] for d in dests) / len(dests), 2) if dests else 0
        top = sorted(dests, key=lambda d: (-d["rating"], d["name"]))[:4]
        return {
            "total_destinasi": len(dests), "total_paket": len(pkgs),
            "total_pemesanan": len(bookings), "total_pendapatan": revenue,
            "avg_rating": avg_rating, "top_destinations": top,
            "recent_bookings": bookings[-5:][::-1],
            "history": self.history[-8:][::-1],
        }

    def report_data(self):
        pkgs = {p["id"]: p for p in self.repo.packages}
        rows = []
        for b in self.repo.bookings:
            p = pkgs.get(b["package_id"])
            rows.append({**b, "package_name": p["name"] if p else "-"})
        by_package: dict[str, dict] = {}
        for r in rows:
            item = by_package.setdefault(r["package_name"], {"bookings": 0, "participants": 0, "revenue": 0})
            item["bookings"] += 1; item["participants"] += r["participants"]; item["revenue"] += r["total_price"]
        reviews = self.repo.reviews
        avg_eval = round(sum(r["similarity_score"] for r in reviews) / len(reviews), 3) if reviews else 0
        return {"bookings": rows, "by_package": by_package, "avg_evaluation": avg_eval,
                "reviews": reviews, "history": self.history[-10:][::-1]}
