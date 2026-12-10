import pytest

pytest.importorskip("fastapi")
pytest.importorskip("httpx")  # needed by TestClient
from fastapi.testclient import TestClient

from jobfeed.api import app

client = TestClient(app)


def test_jobs_example_from_issue():
    r = client.get("/jobs", params={"city": "Pune", "q": "analyst"})
    assert r.status_code == 200
    jobs = r.json()
    assert isinstance(jobs, list) and jobs
    assert all(j["city"] == "Pune" and "analyst" in j["title"].lower() for j in jobs)
    assert r.headers["X-Total-Count"] == str(len(jobs))


def test_jobs_default_is_whole_fresher_feed_newest_first():
    jobs = client.get("/jobs").json()
    assert len(jobs) == 206
    dates = [j["posted_on"] for j in jobs]
    assert dates == sorted(dates, reverse=True)


def test_jobs_fresher_only_false_and_alias_city():
    assert len(client.get("/jobs", params={"fresher_only": "false"}).json()) == 300
    jobs = client.get("/jobs", params={"city": "bangalore"}).json()
    assert jobs and {j["city"] for j in jobs} == {"Bengaluru"}


def test_jobs_unknown_city_is_empty_list_not_error():
    r = client.get("/jobs", params={"city": "Atlantis"})
    assert r.status_code == 200 and r.json() == []


def test_jobs_rejects_bad_input():
    assert client.get("/jobs", params={"fresher_only": "maybe"}).status_code == 422
    assert client.get("/jobs", params={"q": "x" * 101}).status_code == 422


def test_health_and_index():
    assert client.get("/health").json() == {"status": "ok", "jobs_loaded": 325}
    assert client.get("/").json()["try"] == "/jobs?city=Pune&q=analyst"
