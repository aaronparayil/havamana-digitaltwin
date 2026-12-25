"""Tests for who may use the API: which websites (CORS) and which devices (host)."""
import os
import subprocess
import sys
from pathlib import Path

import pytest

ALLOWED = "Access-Control-Allow-Origin"
RUN = '{"start_date": "2010-07-01", "rainfall_change_pct": 0, "temperature_change_c": 0}'


@pytest.mark.parametrize("origin", [
    "http://example.com", "http://localhost:3000", "https://localhost:5173",
    "http://localhost:5173.example.com", "null",
])
def test_other_websites_are_not_allowed(client, db, origin):
    # Without this header, the browser hides the answer from the other website.
    assert ALLOWED not in client.get("/api/runs", headers={"Origin": origin}).headers
    # Before a DELETE, the browser asks first. No header means it never sends it.
    ask_first = client.options("/api/runs/1", headers={"Origin": origin, "Access-Control-Request-Method": "DELETE"})
    assert ALLOWED not in ask_first.headers


@pytest.mark.parametrize("origin", ["http://localhost:5173", "http://127.0.0.1:5173"])
def test_our_own_website_is_allowed(client, db, origin):
    assert client.get("/api/runs", headers={"Origin": origin}).headers[ALLOWED] == origin


def test_another_website_cannot_save_a_run_with_a_plain_text_request(client, db):
    # Browsers send plain text to any site without asking first, so only JSON is accepted.
    res = client.post("/api/runs", data=RUN, content_type="text/plain", headers={"Origin": "http://example.com"})
    assert res.status_code == 400
    assert client.get("/api/runs").get_json() == {"runs": []}


def settings(**env):
    """API_HOST and CORS_ORIGINS as a fresh start of the backend would read them."""
    clean = {k: v for k, v in os.environ.items() if not k.startswith("HAVAMANA_")}
    code = "import config; print(config.API_HOST, *config.CORS_ORIGINS)"
    run = subprocess.run([sys.executable, "-c", code], cwd=Path(__file__).resolve().parent.parent,
                         env={**clean, **env}, capture_output=True, text=True)
    return run.stdout.split()


def test_by_default_only_this_laptop_can_reach_the_api():
    assert settings() == ["127.0.0.1", "http://localhost:5173", "http://127.0.0.1:5173"]


def test_host_and_extra_websites_can_be_set():
    assert settings(HAVAMANA_API_HOST="0.0.0.0", HAVAMANA_CORS_ORIGINS="http://a.test:1, http://b.test,") == [
        "0.0.0.0", "http://localhost:5173", "http://127.0.0.1:5173", "http://a.test:1", "http://b.test"]
