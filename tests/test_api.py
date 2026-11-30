"""The API layer — the module judges actually touch over HTTP — under TestClient.

Covers: catalog, the eco-less cold open over HTTP (auto-detect), the full
consent flow (approve → publish, decline → nothing ships), run listing, page
routing and 404s. Runs use a small corpus (examples=8) to stay fast; the engine
is real, not stubbed.
"""

from __future__ import annotations

import time

import pytest
from fastapi.testclient import TestClient

from seance.api import create_app


@pytest.fixture
def client(tmp_path) -> TestClient:
    app = create_app(runs_root=tmp_path / "runs")
    return TestClient(app)


def _wait_for(client: TestClient, run_id: str, predicate, timeout_s: float = 90.0):
    deadline = time.time() + timeout_s
    while time.time() < deadline:
        snap = client.get(f"/api/runs/{run_id}").json()
        if predicate(snap):
            return snap
        time.sleep(0.4)
    raise AssertionError(f"run {run_id} never satisfied the predicate; last={snap}")


def test_catalog_ranked_and_honest(client):
    rows = client.get("/api/catalog").json()
    assert len(rows) == 13
    assert rows[0]["name"] == "request" and rows[0]["blast_radius"] > 0
    by_name = {r["name"]: r for r in rows}
    assert by_name["docopt"]["vendored"] is True
    assert by_name["evil-leftpad"]["mal"] is True
    # the two honest-failure fixture harnesses are tracked corpses too
    assert by_name["mathbox-nonfix"]["vendored"] is True
    assert by_name["chronos"]["months_dead"] > 0


def test_page_routes_serve_and_404_cleanly(client):
    for page in ("", "console.html", "use-cases.html", "logs.html", "stack.html"):
        assert client.get(f"/{page}").status_code == 200
    assert client.get("/not-a-page.html").status_code == 404
    assert client.get("/api/nope").status_code == 404
    assert client.get("/static/tokens.css").status_code == 200  # compat mount
    assert client.get("/tokens.css").status_code == 200  # bare relative for Pages
    assert client.get("/page.js").status_code == 200
    assert client.get("/app.js").status_code == 200


def test_cold_open_over_http_without_ecosystem(client):
    """The reviewer footgun, guarded at the API layer too: no ecosystem field,
    auto-routed to npm, refused before any execution."""
    run_id = client.post(
        "/api/revive",
        json={"name": "evil-leftpad", "examples": 8},
    ).json()["run_id"]
    snap = _wait_for(client, run_id, lambda s: s["result"] is not None)
    assert snap["result"]["status"] == "refused"
    assert snap["result"]["verdict"] == "SUSPICIOUS"


def test_full_consent_approve_flow_publishes(client):
    run_id = client.post(
        "/api/revive", json={"name": "docopt", "examples": 8}
    ).json()["run_id"]
    _wait_for(client, run_id, lambda s: s["consent_pending"])
    assert client.post(f"/api/runs/{run_id}/consent", json={"approved": True}).json()["ok"]
    snap = _wait_for(client, run_id, lambda s: s["result"] is not None)
    assert snap["result"]["status"] == "safe-to-fork"
    assert snap["result"]["survivor"] == "candidate/c"
    # the evidence bundle exists on disk where the PR link points
    pr = client.get(f"/runs/{run_id}/pr/PULL_REQUEST.md")
    assert pr.status_code == 200 and "Resurrection scorecard" in pr.text


def test_consent_decline_over_http_ships_nothing(client):
    run_id = client.post(
        "/api/revive", json={"name": "docopt", "examples": 8}
    ).json()["run_id"]
    _wait_for(client, run_id, lambda s: s["consent_pending"])
    client.post(f"/api/runs/{run_id}/consent", json={"approved": False})
    snap = _wait_for(client, run_id, lambda s: s["result"] is not None)
    assert snap["result"]["status"] == "declined"
    assert snap["result"]["pr"] is None


def test_consent_endpoint_without_pending_run_409s(client):
    assert client.post("/api/runs/no-such-run/consent", json={"approved": True}).status_code == 409


def test_bogus_explicit_ecosystem_400s(client):
    r = client.post("/api/revive", json={"name": "docopt", "ecosystem": "cargo"})
    assert r.status_code == 400


def test_runs_listing_reflects_finished_runs(client):
    run_id = client.post(
        "/api/revive", json={"name": "evil-leftpad", "examples": 8}
    ).json()["run_id"]
    _wait_for(client, run_id, lambda s: s["result"] is not None)
    listing = client.get("/api/runs").json()
    ids = [r["run_id"] for r in listing]
    assert run_id in ids
