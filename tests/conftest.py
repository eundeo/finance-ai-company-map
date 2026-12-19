"""S3·S4 공통 로컬 서버 및 브라우저."""
import os
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread

import pytest
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def url():
    handler = partial(SimpleHTTPRequestHandler, directory=str(ROOT))
    with ThreadingHTTPServer(("127.0.0.1", 0), handler) as server:
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        yield f"http://127.0.0.1:{server.server_port}/web/"
        server.shutdown()
        thread.join()


@pytest.fixture(scope="module")
def browser():
    with sync_playwright() as pw:
        channel = os.getenv("S3_BROWSER")
        if not channel and not Path(pw.chromium.executable_path).exists():
            channel = "chrome"
        instance = pw.chromium.launch(channel=channel)
        yield instance
        instance.close()


@pytest.fixture
def page(browser):
    tab = browser.new_page(viewport={"width": 1366, "height": 920}, reduced_motion="reduce")
    tab.set_default_timeout(4000)
    yield tab
    tab.close()
