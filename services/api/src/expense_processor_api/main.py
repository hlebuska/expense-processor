"""HTTP API entry point."""

import uvicorn
from fastapi import FastAPI

app = FastAPI(title="Expense Processor API")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


def run() -> None:
    uvicorn.run("expense_processor_api.main:app", host="0.0.0.0", port=8000)
