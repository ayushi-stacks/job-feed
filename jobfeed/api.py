"""HTTP API for the job feed.

Run locally:  uvicorn jobfeed.api:app --reload
Then open:    http://127.0.0.1:8000/jobs?city=Pune&q=analyst
"""
import os
from functools import lru_cache
from typing import Optional

from fastapi import FastAPI, Query, Response
from fastapi.middleware.cors import CORSMiddleware

from jobfeed.feed import DATA_PATH, load, search

app = FastAPI(
    title="Job feed API",
    version="1.0.0",
    description="Fresher job feed built from data/jobs.json. Results are deduplicated, "
                "cities are normalised and jobs are sorted newest first.",
)
# Read-only public data, so any site (e.g. a frontend on another domain) may call it.
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["GET"],
                   expose_headers=["X-Total-Count"])


@lru_cache(maxsize=1)
def get_jobs():
    """Read the JSON file once per process; it does not change while the app runs."""
    return load(os.environ.get("JOBS_PATH", DATA_PATH))


@app.get("/", include_in_schema=False)
def index():
    return {
        "service": "job-feed",
        "try": "/jobs?city=Pune&q=analyst",
        "docs": "/docs",
        "health": "/health",
    }


@app.get("/health", summary="Liveness check")
def health():
    return {"status": "ok", "jobs_loaded": len(get_jobs())}


@app.get("/jobs", summary="Search the job feed (newest first)")
def list_jobs(
    response: Response,
    city: Optional[str] = Query(None, max_length=60, examples=["Pune"],
                                description="City name; case and aliases are ignored (bangalore = Bengaluru)."),
    q: Optional[str] = Query(None, max_length=100, examples=["analyst"],
                             description="Case-insensitive text the job title must contain."),
    fresher_only: bool = Query(True, description="false = include posts that need 2+ years."),
):
    results = search(get_jobs(), city=city, role_contains=q, fresher_only=fresher_only)
    response.headers["X-Total-Count"] = str(len(results))
    response.headers["Cache-Control"] = "public, max-age=300"
    return results


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=int(os.environ.get("PORT", "8000")))
