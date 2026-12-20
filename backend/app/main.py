from fastapi import FastAPI

from app.auth import router

app = FastAPI(title="PayScope")
app.include_router(router)


@app.get("/health")
def health() -> dict[str, str]:
    """Process liveness, independent of database availability."""
    return {"status": "ok"}
