from fastapi import FastAPI

from app.auth import router
from app.employees import router as employee_router

app = FastAPI(title="PayScope")
app.include_router(router)
app.include_router(employee_router)


@app.get("/health")
def health() -> dict[str, str]:
    """Process liveness, independent of database availability."""
    return {"status": "ok"}
