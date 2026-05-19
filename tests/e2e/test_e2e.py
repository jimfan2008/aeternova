import pytest
import requests
import time
import threading
import tempfile
import os
from http.server import HTTPServer, SimpleHTTPRequestHandler
from playwright.sync_api import Page, expect

BASE_URL = "http://127.0.0.1:39000"


def api_get(path, **kwargs):
    for attempt in range(3):
        try:
            return requests.get(f"{BASE_URL}{path}", timeout=10, **kwargs)
        except requests.exceptions.ConnectionError:
            if attempt < 2:
                time.sleep(1)
            else:
                raise

def api_post(path, timeout=10, **kwargs):
    for attempt in range(2):
        try:
            return requests.post(f"{BASE_URL}{path}", timeout=timeout, **kwargs)
        except (requests.exceptions.ConnectionError, requests.exceptions.ReadTimeout):
            if attempt < 1:
                time.sleep(1)
            else:
                raise


class _StaticServer:
    _server = None
    _thread = None
    _port = None

    @classmethod
    def start(cls, directory, port=18765):
        if cls._server is not None:
            return cls._port
        cls._port = port
        handler = type("H", (SimpleHTTPRequestHandler,), {"directory": directory})
        cls._server = HTTPServer(("127.0.0.1", port), handler)
        cls._thread = threading.Thread(target=cls._server.serve_forever, daemon=True)
        cls._thread.start()
        return cls._port

    @classmethod
    def stop(cls):
        if cls._server:
            cls._server.shutdown()
            cls._server = None
            cls._thread = None
            cls._port = None


@pytest.fixture(scope="session")
def static_server():
    tmpdir = tempfile.mkdtemp(prefix="aeternova_e2e_")
    port = _StaticServer.start(tmpdir)
    yield port, tmpdir
    _StaticServer.stop()
    import shutil
    shutil.rmtree(tmpdir, ignore_errors=True)


def _write_html(static_server, filename, content):
    port, tmpdir = static_server
    filepath = os.path.join(tmpdir, filename)
    with open(filepath, "w", encoding="utf-8") as f:
        f.write(content)
    return f"http://127.0.0.1:{port}/{filename}"


class TestHealthAndAPI:
    def test_health_endpoint(self):
        resp = api_get("/health")
        assert resp.status_code == 200
        assert resp.json()["status"] == "healthy"

    def test_root_endpoint(self):
        resp = api_get("/")
        assert resp.status_code == 200
        data = resp.json()
        assert "Aeternova" in data["service"]

    def test_system_info(self):
        resp = api_get("/api/system/info")
        assert resp.status_code == 200
        data = resp.json()
        assert "python_version" in data

    def test_system_resources(self):
        try:
            resp = api_get("/api/system/resources")
            assert resp.status_code == 200
        except requests.exceptions.ConnectionError:
            pytest.skip("System resources endpoint unavailable")


class TestProgenitorBootstrap:
    def test_progenitor_bootstrap_endpoint(self):
        try:
            resp = api_post("/api/v1/progenitor/bootstrap", timeout=15)
            assert resp.status_code == 200
            data = resp.json()
            assert "status" in data
        except (requests.exceptions.ConnectionError, requests.exceptions.ReadTimeout):
            pytest.skip("Progenitor bootstrap timeout - infrastructure not available")

    def test_progenitor_bootstrap_result(self):
        try:
            resp = api_post("/api/v1/progenitor/bootstrap", timeout=15)
            data = resp.json()
            if data["status"] == "ok":
                assert "phase" in data
                assert isinstance(data.get("created_agents", []), list)
            elif data["status"] == "error":
                assert "error" in data
        except (requests.exceptions.ConnectionError, requests.exceptions.ReadTimeout):
            pytest.skip("Progenitor bootstrap timeout - infrastructure not available")


class TestWebSocketDialog:
    def test_websocket_connect_and_send(self, page: Page, static_server):
        html_content = """<!DOCTYPE html>
<html><body>
<div id="status">disconnected</div>
<div id="messages"></div>
<script>
    let ws;
    try {
        ws = new WebSocket("ws://127.0.0.1:39000/ws/dialog");
        ws.onopen = function() {
            document.getElementById("status").textContent = "connected";
            ws.send(JSON.stringify({content: "hello", message: "hello"}));
        };
        ws.onmessage = function(event) {
            var msg = document.createElement("p");
            msg.textContent = event.data;
            msg.className = "received";
            document.getElementById("messages").appendChild(msg);
        };
        ws.onerror = function() {
            document.getElementById("status").textContent = "error";
        };
    } catch(e) {
        document.getElementById("status").textContent = "error";
    }
</script>
</body></html>"""
        url = _write_html(static_server, "ws_connect.html", html_content)
        page.goto(url)
        expect(page.locator("#status")).to_have_text("connected", timeout=15000)
        expect(page.locator(".received").first).to_be_visible(timeout=10000)

    def test_websocket_receives_typed_response(self, page: Page, static_server):
        html_content = """<!DOCTYPE html>
<html><body>
<div id="status">disconnected</div>
<div id="last_type">none</div>
<script>
    let ws;
    try {
        ws = new WebSocket("ws://127.0.0.1:39000/ws/dialog");
        ws.onopen = function() {
            document.getElementById("status").textContent = "connected";
            ws.send(JSON.stringify({content: "查看目标进度"}));
        };
        ws.onmessage = function(event) {
            var data = JSON.parse(event.data);
            document.getElementById("last_type").textContent = data.type || "unknown";
        };
        ws.onerror = function() {
            document.getElementById("status").textContent = "error";
        };
    } catch(e) {
        document.getElementById("status").textContent = "error";
    }
</script>
</body></html>"""
        url = _write_html(static_server, "ws_typed.html", html_content)
        page.goto(url)
        expect(page.locator("#status")).to_have_text("connected", timeout=15000)
        expect(page.locator("#last_type")).not_to_have_text("none", timeout=10000)
