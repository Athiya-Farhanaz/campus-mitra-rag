"""
Automated API tests for the CMRTC RAG Chatbot Flask backend.
Run: pytest Backend/tests/test_api.py -v
"""

import os
import sys

import pytest

BACKEND_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if BACKEND_DIR not in sys.path:
    sys.path.insert(0, BACKEND_DIR)

import main as backend  # noqa: E402


@pytest.fixture
def client():
    backend.app.config["TESTING"] = True
    with backend.app.test_client() as test_client:
        yield test_client


def test_health_endpoint(client):
    resp = client.get("/health")
    assert resp.status_code == 200
    data = resp.get_json()
    assert data["status"] == "ok"
    assert data["college"] == "CMR Technical Campus (CMRTC)"
    assert data["documents"] >= 25
    assert data["retrieval_mode"] in ("tfidf", "faiss-svd", "faiss-minilm")


def test_search_requires_query(client):
    resp = client.post("/search", json={"query": "   "})
    assert resp.status_code == 400
    assert "error" in resp.get_json()


def test_search_eapcet_code(client):
    resp = client.post("/search", json={"query": "What is the EAPCET code for CMRTC?"})
    assert resp.status_code == 200
    data = resp.get_json()
    assert "CMRG" in data["generated_response"]
    assert isinstance(data["sources"], list)


def test_search_placements(client):
    resp = client.post("/search", json={"query": "Tell me about placements and recruiters"})
    assert resp.status_code == 200
    data = resp.get_json()
    text = data["generated_response"].lower()
    assert any(kw in text for kw in ("placement", "package", "recruit", "lpa"))


def test_search_nirf_scraped_content(client):
    resp = client.post("/search", json={"query": "What is CMRTC NIRF ranking 2025?"})
    assert resp.status_code == 200
    data = resp.get_json()
    assert "201" in data["generated_response"] or "nirf" in data["generated_response"].lower()


def test_search_hostel_fees(client):
    resp = client.post("/search", json={"query": "What are the hostel fees at CMRTC?"})
    assert resp.status_code == 200
    data = resp.get_json()
    assert "hostel" in data["generated_response"].lower()


def test_get_attendance_endpoint(client):
    resp = client.post("/get-attendance", json={"rollNumber": "227R1A0501"})
    assert resp.status_code == 200
    data = resp.get_json()
    assert "erp_url" in data
    assert "227R1A0501" in data["message"]


def test_feedback_endpoint(client):
    resp = client.post(
        "/feedback",
        json={"query": "What is CMRG?", "response": "CMRTC code", "rating": "up"},
    )
    assert resp.status_code == 200
    assert resp.get_json()["status"] == "recorded"


def test_feedback_rejects_invalid_rating(client):
    resp = client.post(
        "/feedback",
        json={"query": "test", "response": "test", "rating": "invalid"},
    )
    assert resp.status_code == 400


def test_stats_endpoint(client):
    resp = client.get("/stats")
    assert resp.status_code == 200
    data = resp.get_json()
    assert "documents" in data
    assert "categories" in data
    assert "feedback" in data
