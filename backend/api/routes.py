import asyncio
from fastapi import APIRouter, HTTPException
from fastapi.responses import JSONResponse
from backend.business_logic.exceptions import DomainError
from backend.config import masked_secret
from .schemas import PackageCreate, BookingCreate, ReviewCreate

def create_api_router(service, tracker) -> APIRouter:
    router = APIRouter(prefix="/api", tags=["REST API"])

    @router.get("/destinations", summary="Daftar destinasi (untuk CSR)")
    async def get_destinations():
        await asyncio.sleep(0.4)
        return {"data": service.list_destinations()}

    @router.post("/packages", status_code=201, summary="Tambah paket wisata")
    def create_package(payload: PackageCreate):
        try:
            return service.create_package(payload.model_dump())
        except DomainError as exc:
            raise HTTPException(status_code=400, detail=str(exc))

    @router.get("/packages", summary="Daftar paket wisata")
    def list_packages():
        return {"data": service.list_packages()}

    @router.post("/bookings", status_code=201, summary="Daftar pemesanan (token UUID)")
    def create_booking(payload: BookingCreate):
        try:
            return service.create_booking(payload.model_dump())
        except DomainError as exc:
            raise HTTPException(status_code=400, detail=str(exc))

    @router.get("/bookings", summary="Daftar pemesanan")
    def list_bookings():
        return {"data": service.list_bookings()}

    @router.post("/evaluate-review", status_code=201, summary="Evaluasi ulasan dengan AI")
    def evaluate_review(payload: ReviewCreate):
        try:
            return service.evaluate_review(payload.customer_name, payload.rating, payload.text)
        except DomainError as exc:
            raise HTTPException(status_code=400, detail=str(exc))

    @router.get("/reviews", summary="Daftar hasil evaluasi ulasan")
    def list_reviews():
        return {"data": service.list_reviews()}

    @router.get("/audit-log", summary="Ringkasan audit log")
    def audit_log():
        return tracker.snapshot()

    @router.get("/config", summary="Konfigurasi aman (masked)")
    def config():
        return {"app_name": "JelajahNusantara", "secret_token": masked_secret(), "secret_token_set": bool(masked_secret() != "(belum diatur)")}

    @router.get("/demo-error", summary="Simulasi error 500 untuk audit log")
    def demo_error():
        return JSONResponse(status_code=500, content={"error": "Simulasi error server"})

    return router
