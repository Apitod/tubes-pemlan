"""JelajahNusantara — Sistem Informasi Pariwisata (FastAPI)."""
from contextlib import asynccontextmanager
from datetime import datetime
import json
from fastapi import FastAPI, Request, WebSocket, WebSocketDisconnect
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from backend.audit_log.tracker import LogEntry, MemoryLogTracker
from backend.business_logic.exceptions import DomainError
from backend.business_logic.service import TourismService
from backend.api.routes import create_api_router
from backend.assistant.routes import create_assistant_router
from backend.assistant.service import AssistantService
from backend.presentation.routes import create_web_router
from backend.websocket.manager import ConnectionManager

tracker = MemoryLogTracker()
service = TourismService()
assistant = AssistantService(service)
manager = ConnectionManager()


@asynccontextmanager
async def lifespan(app: FastAPI):
    manager.start()
    try:
        yield
    finally:
        manager.stop()


app = FastAPI(
    title="JelajahNusantara — Sistem Informasi Pariwisata",
    description="Tugas Final Praktikum Pemrograman Lanjutan — 10 materi praktikum terintegrasi.",
    version="1.0.0",
    lifespan=lifespan,
)
app.mount("/static", StaticFiles(directory="frontend"), name="static")
app.include_router(create_api_router(service, tracker))
app.include_router(create_assistant_router(assistant))
app.include_router(create_web_router(service, tracker))


@app.middleware("http")
async def audit_middleware(request: Request, call_next):
    response = await call_next(request)
    entry = LogEntry(
        ip_address=request.client.host if request.client else "unknown",
        endpoint=request.url.path,
        status_code=response.status_code,
    )
    tracker.record_log(entry)
    return response


@app.exception_handler(DomainError)
async def domain_error_handler(request: Request, exc: DomainError):
    return JSONResponse(status_code=400, content={"detail": str(exc)})


@app.websocket("/ws/monitoring")
async def ws_monitoring(websocket: WebSocket):
    await manager.connect(websocket)
    try:
        while True:
            raw = await websocket.receive_text()
            try:
                data = json.loads(raw)
                message = str(data.get("message", "")).strip()[:200] or "(kosong)"
            except Exception:
                message = raw[:200]
            await manager.broadcast({
                "type": "chat",
                "sender": "Pengguna",
                "message": message,
                "online": manager.online_count(),
                "timestamp": datetime.now().strftime("%H:%M:%S"),
            })
    except WebSocketDisconnect:
        manager.disconnect(websocket)
        await manager.broadcast({
            "type": "presence",
            "online": manager.online_count(),
            "message": "Pengguna terputus",
            "timestamp": datetime.now().strftime("%H:%M:%S"),
        })
    except Exception:
        manager.disconnect(websocket)
