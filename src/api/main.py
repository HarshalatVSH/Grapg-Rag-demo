"""FastAPI application factory."""

from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from src.core.config import settings
from src.core.logging import configure_logging
from src.graph.connection import get_driver, close_driver
from src.api.routers import health, claims, denials, resubmissions, eob, rag, stats, sync, audit


@asynccontextmanager
async def lifespan(app: FastAPI):
    configure_logging(settings.log_level, settings.log_format)
    await get_driver()
    yield
    await close_driver()


app = FastAPI(title="PMS Graph RAG — Billing & AR Recovery", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health.router)
app.include_router(claims.router, prefix="/claims", tags=["claims"])
app.include_router(denials.router, prefix="/denials", tags=["denials"])
app.include_router(resubmissions.router, prefix="/resubmissions", tags=["resubmissions"])
app.include_router(eob.router, prefix="/eob", tags=["eob"])
app.include_router(rag.router, prefix="/rag", tags=["rag"])
app.include_router(stats.router, prefix="/stats", tags=["stats"])
app.include_router(sync.router, prefix="/sync", tags=["sync"])
app.include_router(audit.router, prefix="/audit", tags=["audit"])
