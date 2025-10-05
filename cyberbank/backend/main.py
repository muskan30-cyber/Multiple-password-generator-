from __future__ import annotations
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from typing import Dict, Any
from pathlib import Path

from . import db
from . import qr_analyzer

app = FastAPI(title="Cybersecurity Framework for Rural Digital Banking")

# CORS (for demo; in production restrict to your domain)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class RegisterRequest(BaseModel):
    user_id: str = Field(..., min_length=2, max_length=64)
    device_id: str = Field(..., min_length=8, max_length=128)


class VerifyTxnRequest(BaseModel):
    user_id: str
    device_id: str
    qr_data: str


class PanicRequest(BaseModel):
    user_id: str
    device_id: str


@app.on_event("startup")
def _startup() -> None:
    db.init_db()


@app.get("/api/health")
def health() -> Dict[str, str]:
    return {"status": "ok"}


@app.post("/api/register_device")
def register_device(payload: RegisterRequest) -> Dict[str, Any]:
    record = db.upsert_user(payload.user_id, payload.device_id)
    return {"ok": True, "user": record}


@app.get("/api/status/{user_id}")
def status(user_id: str) -> Dict[str, Any]:
    user = db.get_user(user_id)
    if not user:
        return {"registered": False}
    return {
        "registered": True,
        "user_id": user["user_id"],
        "device_id": user["device_id"],
        "blocked": bool(user["blocked"]),
        "created_at": user["created_at"],
    }


@app.post("/api/verify_transaction")
def verify_transaction(payload: VerifyTxnRequest) -> Dict[str, Any]:
    exists, device_match, blocked = db.verify_device(payload.user_id, payload.device_id)

    if not exists:
        decision = "rejected"
        reason = "user-not-registered"
        db.log_transaction(payload.user_id, payload.device_id, payload.qr_data, 1.0, decision, reason)
        return {"ok": False, "decision": decision, "reason": reason, "risk": 1.0}

    if not device_match:
        decision = "rejected"
        reason = "device-mismatch"
        db.log_transaction(payload.user_id, payload.device_id, payload.qr_data, 1.0, decision, reason)
        return {"ok": False, "decision": decision, "reason": reason, "risk": 1.0}

    if blocked:
        decision = "rejected"
        reason = "account-blocked"
        db.log_transaction(payload.user_id, payload.device_id, payload.qr_data, 1.0, decision, reason)
        return {"ok": False, "decision": decision, "reason": reason, "risk": 1.0}

    risk, reasons, info = qr_analyzer.assess_qr(payload.qr_data)
    threshold = 0.6
    if risk >= threshold:
        decision = "rejected"
        reason = ",".join(reasons) if reasons else "high-risk"
    else:
        decision = "approved"
        reason = ",".join(reasons) if reasons else "low-risk"

    db.log_transaction(payload.user_id, payload.device_id, payload.qr_data, risk, decision, reason)
    return {
        "ok": decision == "approved",
        "decision": decision,
        "risk": risk,
        "reasons": reasons,
        "parsed": info,
    }


@app.post("/api/panic")
def panic(payload: PanicRequest) -> Dict[str, Any]:
    exists, device_match, _ = db.verify_device(payload.user_id, payload.device_id)
    if not exists:
        return {"ok": False, "error": "user-not-registered"}
    if not device_match:
        return {"ok": False, "error": "device-mismatch"}
    user = db.block_user(payload.user_id)
    return {"ok": True, "blocked": True, "user": user}


# Serve the frontend
FRONTEND_DIR = Path(__file__).resolve().parent.parent / "frontend"
app.mount("/app", StaticFiles(directory=str(FRONTEND_DIR), html=True), name="app")
