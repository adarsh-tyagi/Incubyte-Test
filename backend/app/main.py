from fastapi import FastAPI

app = FastAPI(title="PayScope")


@app.get("/health")
def health() -> dict[str, str]:
    """Process liveness, independent of database availability."""
    return {"status": "ok"}
