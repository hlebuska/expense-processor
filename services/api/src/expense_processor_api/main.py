"""HTTP API entry point."""

import asyncio
import os
from contextlib import asynccontextmanager

import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .auth.router import router as auth_router
from .transactions.router import router as transactions_router
from .uploads.outbox_scheduler import run_outbox_scheduler
from .uploads.router import router as uploads_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    publisher_task = asyncio.create_task(run_outbox_scheduler())
    try:
        yield
    finally:
        publisher_task.cancel()
        try:
            await publisher_task
        except asyncio.CancelledError:
            pass


app = FastAPI(title="Expense Processor API", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        origin.strip()
        for origin in os.getenv(
            "CORS_ALLOWED_ORIGINS",
            "http://localhost:5173,http://127.0.0.1:5173",
        ).split(",")
        if origin.strip()
    ],
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(auth_router)
app.include_router(uploads_router)
app.include_router(transactions_router)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


def run() -> None:
    uvicorn.run("expense_processor_api.main:app", host="0.0.0.0", port=8000)
