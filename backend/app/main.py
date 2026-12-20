from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.auth import router
from app.employees import router as employee_router
from app.reporting import router as reporting_router
from app.salaries import router as salary_router

app = FastAPI(title="PayScope")
app.include_router(router)
app.include_router(reporting_router)
app.include_router(employee_router)
app.include_router(salary_router)


@app.get("/health")
def health() -> dict[str, str]:
    """Process liveness, independent of database availability."""
    return {"status": "ok"}


frontend = Path(__file__).resolve().parents[2] / "frontend" / "dist"
if (frontend / "index.html").is_file():
    app.mount("/assets", StaticFiles(directory=frontend), name="frontend")

    @app.get("/", include_in_schema=False)
    def home() -> FileResponse:
        return FileResponse(frontend / "index.html")
