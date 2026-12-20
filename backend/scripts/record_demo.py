"""Record a browser walkthrough against a private disposable demo database."""

import os
import secrets
import socket
import tempfile
import threading
import time
from pathlib import Path

import uvicorn
from sqlalchemy import URL, create_engine

from app.main import app, frontend
from app.models import Base
from scripts.bootstrap import prepare_demo

ROOT = Path(__file__).resolve().parents[2]


def walkthrough(url, email, password, folder):
    from playwright.sync_api import expect, sync_playwright

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        size = {"width": 1440, "height": 900}
        context = browser.new_context(
            viewport=size, record_video_dir=str(folder), record_video_size=size
        )
        page = context.new_page()
        page.set_default_timeout(60000)
        page.on("response", lambda r: print(r.status, r.url.split("?")[0], flush=True))
        page.goto(url)
        page.locator("[name=email]").fill(email)
        page.locator("[name=password]").fill(password)
        page.wait_for_timeout(1600)
        page.get_by_role("button", name="Sign in").click()
        expect(page.locator(".cards")).to_contain_text("9,500", timeout=60000)
        page.wait_for_timeout(3500)
        for key, value in [
            ("Country", "India"),
            ("Department", "Engineering"),
            ("Level", "Senior"),
        ]:
            with page.expect_response(lambda r: "analytics/dashboard?" in r.url):
                page.get_by_label(key, exact=True).select_option(label=value)
            page.wait_for_timeout(1400)
        page.locator(".cards").wait_for()
        page.get_by_role("button", name="View employees").click()
        page.get_by_role("button", name="Add employee").click()
        dialog = page.get_by_role("dialog")
        for field, value in {
            "name": "Mira Kumar",
            "email": "mira@example.org",
            "country": "India",
            "department": "Engineering",
            "job_title": "Software Engineer",
            "level": "Senior",
            "code": "DEMO42",
            "joining_date": "2024-01-01",
            "annual_salary": "1000000",
        }.items():
            dialog.locator(f"[name={field}]").fill(value)
            page.wait_for_timeout(250)
        dialog.locator("[name=currency]").select_option("INR")
        page.wait_for_timeout(1600)
        dialog.get_by_role("button", name="Add employee").click()
        dialog.locator(".history").wait_for()
        page.wait_for_timeout(2200)
        dialog.get_by_role("button", name="Revise salary").click()
        dialog.locator("[name=annual_salary]").fill("1100000")
        dialog.locator("[name=effective_date]").fill("2025-01-01")
        dialog.locator("[name=reason]").fill("Annual performance review")
        page.wait_for_timeout(2200)
        dialog.get_by_role("button", name="Revise salary").click()
        expect(dialog).to_contain_text("10.00%")
        page.wait_for_timeout(3200)
        page.keyboard.press("Escape")
        page.get_by_label("Search employees").fill("DEMO42")
        expect(page.locator("tbody tr")).to_have_count(1)
        with page.expect_download() as download:
            page.get_by_role("button", name="Export CSV").click()
        assert "DEMO42" in download.value.path().read_text(encoding="utf-8-sig")
        page.wait_for_timeout(1800)
        page.get_by_role("button", name="Mira Kumar").click()
        dialog.get_by_role("button", name="Deactivate").click()
        dialog.get_by_role("button", name="Deactivate").click()
        expect(dialog.get_by_role("button", name="Reactivate")).to_be_visible()
        expect(dialog.locator(".history")).to_have_count(2)
        page.wait_for_timeout(2000)
        page.keyboard.press("Escape")
        page.get_by_role("button", name="Sign out").click()
        page.locator("[name=email]").wait_for()
        page.wait_for_timeout(900)
        video = page.video
        context.close()
        output = ROOT / f"PayScope-demo-{time.time_ns()}.webm"
        video.save_as(str(output))
        browser.close()
        print(f"Saved {output}")


def main():
    if not (frontend / "index.html").exists():
        raise SystemExit("Build the frontend first.")
    email, password = "reviewer@example.org", secrets.token_urlsafe(24)
    with tempfile.TemporaryDirectory(dir=ROOT) as tmp, socket.socket() as sock:
        url = URL.create("sqlite", database=str(Path(tmp) / "demo.db"))
        os.environ["DATABASE_URL"] = str(url)
        os.environ["JWT_SECRET"] = secrets.token_hex(32)
        engine = create_engine(url)
        with engine.begin() as conn:
            Base.metadata.create_all(conn)
            prepare_demo(conn, email, password)
        engine.dispose()
        from app.db import get_engine

        sock.bind(("127.0.0.1", 0))
        server = uvicorn.Server(uvicorn.Config(app, log_level="warning"))
        worker = threading.Thread(target=server.run, kwargs={"sockets": [sock]}, daemon=True)
        worker.start()
        try:
            for _ in range(100):
                if server.started:
                    break
                time.sleep(0.1)
            if not server.started:
                raise RuntimeError("Demo server failed to start")
            walkthrough(f"http://127.0.0.1:{sock.getsockname()[1]}", email, password, Path(tmp))
        finally:
            server.should_exit = True
            worker.join(timeout=60)
            get_engine().dispose()


if __name__ == "__main__":
    main()
