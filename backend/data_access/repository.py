"""Data Access Layer — in-memory repository dengan data awal pariwisata."""
from copy import deepcopy
from itertools import count
import uuid

class InMemoryRepository:
    def __init__(self) -> None:
        self._destination_seq = count(1)
        self._package_seq = count(1)
        self._booking_seq = count(1)
        self._review_seq = count(1)
        self.destinations = [
            {"id": 1, "name": "Danau Toba", "category": "Alam", "location": "Sumatera Utara",
             "description": "Danau vulkanik terbesar di dunia dengan Pulau Samosir di tengahnya.",
             "ticket_price": 50000, "capacity": 500, "rating": 4.8},
            {"id": 2, "name": "Candi Borobudur", "category": "Budaya", "location": "Jawa Tengah",
             "description": "Candi Buddha terbesar di dunia, warisan budaya UNESCO.",
             "ticket_price": 50000, "capacity": 1000, "rating": 4.9},
            {"id": 3, "name": "Pantai Kuta", "category": "Bahari", "location": "Bali",
             "description": "Pantai pasir putih dengan ombak yang cocok untuk surfing.",
             "ticket_price": 0, "capacity": 800, "rating": 4.6},
            {"id": 4, "name": "Gunung Bromo", "category": "Alam", "location": "Jawa Timur",
             "description": "Gunung berapi aktif dengan pemandangan sunrise ikonik.",
             "ticket_price": 35000, "capacity": 600, "rating": 4.7},
        ]
        self.packages = [
            {"id": 1, "name": "Paket Danau Toba 3H2M", "destination_id": 1, "duration_days": 3,
             "price": 1850000, "capacity": 20, "description": "Toba, Samosir, dan Tomok."},
            {"id": 2, "name": "Borobudur Sunrise", "destination_id": 2, "duration_days": 2,
             "price": 950000, "capacity": 15, "description": "Sunrise punthuk Setumbu dan Borobudur."},
            {"id": 3, "name": "Bromo Adventure", "destination_id": 4, "duration_days": 2,
             "price": 1250000, "capacity": 18, "description": "Bromo, Bukit Teletubbies, dan Kawah."},
        ]
        self.bookings = [
            {"id": 1, "token": str(uuid.uuid4()), "package_id": 1, "customer_name": "Razan",
             "email": "razan@example.com", "participants": 2, "visit_date": "2027-01-10",
             "total_price": 3700000, "tax": 185000, "status": "CONFIRMED"},
        ]
        self.reviews = []
        self._destination_seq = count(len(self.destinations) + 1)
        self._package_seq = count(len(self.packages) + 1)
        self._booking_seq = count(len(self.bookings) + 1)
        self._review_seq = count(1)

    def list_destinations(self): return deepcopy(self.destinations)
    def get_destination(self, did):
        return next((deepcopy(d) for d in self.destinations if d["id"] == did), None)
    def create_destination(self, data):
        item = {"id": next(self._destination_seq), **data}
        self.destinations.append(item)
        return deepcopy(item)
    def update_destination(self, did, data):
        for i, d in enumerate(self.destinations):
            if d["id"] == did:
                self.destinations[i] = {"id": did, **data}
                return deepcopy(self.destinations[i])
        return None
    def delete_destination(self, did):
        before = len(self.destinations)
        self.destinations = [d for d in self.destinations if d["id"] != did]
        return len(self.destinations) < before

    def list_packages(self): return deepcopy(self.packages)
    def get_package(self, pid):
        return next((deepcopy(p) for p in self.packages if p["id"] == pid), None)
    def create_package(self, data):
        item = {"id": next(self._package_seq), **data}
        self.packages.append(item)
        return deepcopy(item)
    def delete_package(self, pid):
        before = len(self.packages)
        self.packages = [p for p in self.packages if p["id"] != pid]
        return len(self.packages) < before

    def list_bookings(self): return deepcopy(self.bookings)
    def create_booking(self, data):
        item = {"id": next(self._booking_seq), **data}
        self.bookings.append(item)
        return deepcopy(item)

    def list_reviews(self): return deepcopy(self.reviews)
    def create_review(self, data):
        item = {"id": next(self._review_seq), **data}
        self.reviews.append(item)
        return deepcopy(item)
