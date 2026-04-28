import os
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from fastapi import FastAPI, Header, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import create_engine, Column, Integer, String, DateTime, Text, UniqueConstraint
from sqlalchemy.orm import declarative_base, sessionmaker
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.types import JSON

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./estado_pago_online.db")
API_KEY = os.getenv("API_KEY", "CAMBIAR_ESTA_CLAVE")

engine = create_engine(DATABASE_URL, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)
Base = declarative_base()

JsonType = JSONB if DATABASE_URL.startswith("postgres") else JSON

class SyncRecord(Base):
    __tablename__ = "sync_records"
    id = Column(Integer, primary_key=True, index=True)
    module = Column(String(80), nullable=False)       # sondajes / movimiento
    table_name = Column(String(120), nullable=False)  # pozos, daily_records, equipos, etc.
    record_pk = Column(String(120), nullable=False)   # id local convertido a texto
    data = Column(JsonType, nullable=False)
    updated_at = Column(DateTime(timezone=True), nullable=False)
    client_id = Column(String(120), nullable=False, default="pc")
    deleted = Column(Integer, nullable=False, default=0)
    __table_args__ = (UniqueConstraint("module", "table_name", "record_pk", name="uq_sync_record"),)

class SyncLog(Base):
    __tablename__ = "sync_log"
    id = Column(Integer, primary_key=True)
    event = Column(Text, nullable=False)
    created_at = Column(DateTime(timezone=True), nullable=False)

Base.metadata.create_all(bind=engine)
app = FastAPI(title="Estado de Pago Online API", version="1.0.0")

class PushItem(BaseModel):
    module: str
    table_name: str
    record_pk: str
    data: Dict[str, Any]
    updated_at: Optional[str] = None
    deleted: int = 0

class PushRequest(BaseModel):
    client_id: str = Field(default="pc")
    items: List[PushItem]

class PullRequest(BaseModel):
    module: Optional[str] = None
    since: Optional[str] = None


def check_key(x_api_key: Optional[str]):
    if x_api_key != API_KEY:
        raise HTTPException(status_code=401, detail="API key incorrecta")


def parse_dt(value: Optional[str]):
    if not value:
        return datetime.now(timezone.utc)
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except Exception:
        return datetime.now(timezone.utc)

@app.get("/health")
def health():
    return {"ok": True, "service": "estado_pago_online", "time": datetime.now(timezone.utc).isoformat()}

@app.post("/api/v1/sync/push")
def push(payload: PushRequest, x_api_key: Optional[str] = Header(default=None)):
    check_key(x_api_key)
    db = SessionLocal()
    count = 0
    try:
        for item in payload.items:
            incoming_dt = parse_dt(item.updated_at)
            rec = db.query(SyncRecord).filter_by(module=item.module, table_name=item.table_name, record_pk=item.record_pk).first()
            if rec is None:
                rec = SyncRecord(module=item.module, table_name=item.table_name, record_pk=item.record_pk)
                db.add(rec)
            # regla simple: el dato más nuevo reemplaza al anterior
            if not rec.updated_at or incoming_dt >= rec.updated_at:
                rec.data = item.data
                rec.updated_at = incoming_dt
                rec.client_id = payload.client_id
                rec.deleted = item.deleted
                count += 1
        db.add(SyncLog(event=f"push {count} registros desde {payload.client_id}", created_at=datetime.now(timezone.utc)))
        db.commit()
        return {"ok": True, "upserted": count}
    finally:
        db.close()

@app.post("/api/v1/sync/pull")
def pull(payload: PullRequest, x_api_key: Optional[str] = Header(default=None)):
    check_key(x_api_key)
    db = SessionLocal()
    try:
        q = db.query(SyncRecord)
        if payload.module:
            q = q.filter(SyncRecord.module == payload.module)
        if payload.since:
            q = q.filter(SyncRecord.updated_at >= parse_dt(payload.since))
        rows = q.order_by(SyncRecord.updated_at.asc()).all()
        return {"ok": True, "items": [
            {"module": r.module, "table_name": r.table_name, "record_pk": r.record_pk, "data": r.data, "updated_at": r.updated_at.isoformat(), "deleted": r.deleted}
            for r in rows
        ]}
    finally:
        db.close()

@app.get("/api/v1/admin/resumen")
def resumen(x_api_key: Optional[str] = Header(default=None)):
    check_key(x_api_key)
    db = SessionLocal()
    try:
        total = db.query(SyncRecord).count()
        return {"ok": True, "total_registros_online": total}
    finally:
        db.close()
