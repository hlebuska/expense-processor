"""HTTP API entry point."""

import uvicorn
from fastapi import FastAPI

from .auth.router import router as auth_router
from .uploads.router import router as uploads_router

app = FastAPI(title="Expense Processor API")
app.include_router(auth_router)
app.include_router(uploads_router)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


def run() -> None:
    uvicorn.run("expense_processor_api.main:app", host="0.0.0.0", port=8000)
