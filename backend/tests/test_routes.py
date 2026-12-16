"""Route checks for every endpoint main.py exposes, plus CORS boundaries."""
import pytest
from fastapi.testclient import TestClient

import main

client = TestClient(main.app)

# Every route the API should expose. A new endpoint fails this until it is listed (and tested) here.
EXPECTED_ROUTES = {
    ("GET", "/"),
    ("GET", "/cors"),
    ("GET", "/api/health"),
}
DOCS_ROUTES = {"/openapi.json", "/docs", "/docs/oauth2-redirect", "/redoc"}


def test_route_inventory_matches():
    found = {
        (m, r.path)
        for r in main.app.routes
        if r.path not in DOCS_ROUTES
        for m in getattr(r, "methods", set()) - {"HEAD"}
    }
    assert found == EXPECTED_ROUTES


def test_root():
    r = client.get("/")
    assert r.status_code == 200
    assert r.json() == {"Hello": "World"}


def test_cors_route():
    r = client.get("/cors")
    assert r.status_code == 200
    assert r.json() == {"message": "This is a cors enabled response"}


@pytest.mark.parametrize("path", ["/docs", "/openapi.json", "/redoc"])
def test_docs_served(path):
    assert client.get(path).status_code == 200


@pytest.mark.parametrize("path", ["/nope", "/api", "/api/healthz", "/API/HEALTH"])
def test_unknown_routes_404(path):
    assert client.get(path).status_code == 404


@pytest.mark.parametrize("method,path", [("post", "/"), ("put", "/cors"), ("delete", "/api/health"), ("patch", "/")])
def test_wrong_method_405(method, path):
    assert getattr(client, method)(path).status_code == 405


def test_trailing_slash_redirects():
    r = client.get("/api/health/", follow_redirects=False)
    assert r.status_code == 307
    assert r.headers["location"].endswith("/api/health")


# --- /api/health with the DB up and down (engine is swapped, no Postgres needed) ---

class _Conn:
    def __init__(self, fail):
        self.fail = fail

    async def __aenter__(self):
        if self.fail:
            raise ConnectionRefusedError("db down")
        return self

    async def __aexit__(self, *a):
        return False

    async def execute(self, _stmt):
        return None


class _Engine:
    def __init__(self, fail):
        self.fail = fail

    def connect(self):
        return _Conn(self.fail)


def test_health_db_up(monkeypatch):
    monkeypatch.setattr(main, "engine", _Engine(fail=False))
    r = client.get("/api/health")
    assert r.status_code == 200
    assert r.json() == {"status": "healthy", "database": "connected"}


def test_health_db_down(monkeypatch):
    monkeypatch.setattr(main, "engine", _Engine(fail=True))
    r = client.get("/api/health")
    body = r.json()
    assert r.status_code == 503
    assert body["status"] == "unhealthy"
    assert body["database"] == "disconnected"
    assert "db down" in body["error"]


def test_health_db_down_is_503(monkeypatch):
    monkeypatch.setattr(main, "engine", _Engine(fail=True))
    assert client.get("/api/health").status_code == 503


# --- CORS: allowed list vs. near-miss origins (BVA on scheme, host, port) ---

ALLOWED = ["http://localhost:5173", "http://localhost:8000", "http://127.0.0.1:5173"]
DENIED = [
    "http://localhost:5172",       # port -1
    "http://localhost:5174",       # port +1
    "https://localhost:5173",      # scheme
    "http://127.0.0.1:8000",       # host/port combo not listed
    "http://localhost",            # no port
    "http://evil.localhost:5173",  # subdomain
    "null",
]


@pytest.mark.parametrize("origin", ALLOWED)
def test_cors_allowed_origin(origin):
    r = client.get("/", headers={"Origin": origin})
    assert r.headers.get("access-control-allow-origin") == origin
    assert r.headers.get("access-control-allow-credentials") == "true"


@pytest.mark.parametrize("origin", DENIED)
def test_cors_denied_origin(origin):
    r = client.get("/", headers={"Origin": origin})
    assert "access-control-allow-origin" not in r.headers


@pytest.mark.parametrize("origin", ALLOWED)
def test_cors_preflight_allowed(origin):
    r = client.options("/api/health", headers={"Origin": origin, "Access-Control-Request-Method": "GET"})
    assert r.status_code == 200
    assert r.headers["access-control-allow-origin"] == origin


@pytest.mark.parametrize("origin", DENIED)
def test_cors_preflight_denied(origin):
    r = client.options("/api/health", headers={"Origin": origin, "Access-Control-Request-Method": "GET"})
    assert r.status_code == 400
