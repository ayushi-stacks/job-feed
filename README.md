# job-feed

A small Python job feed for freshers, built on the `job-feed-starter` hiring task.
`jobfeed/feed.py` cleans `data/jobs.json` (325 fictional posts) into a fresher-only feed,
and `jobfeed/api.py` serves it over HTTP as `GET /jobs?city=Pune&q=analyst`.

- Task brief: [`ISSUE.md`](ISSUE.md)
- What broke, what changed, what I threw away: [`NOTES.md`](NOTES.md)
- Live API: <https://job-feed-api-esmj.onrender.com/jobs?city=Pune&q=analyst>
  (free plan: the first request after idling can take about a minute)

## Quick start

Python 3.9 or newer.

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate    macOS/Linux: source .venv/bin/activate
pip install -r requirements-dev.txt

pytest -q                                   # 25 tests
uvicorn jobfeed.api:app --reload            # http://127.0.0.1:8000
```

Then open <http://127.0.0.1:8000/jobs?city=Pune&q=analyst> or the interactive docs at
<http://127.0.0.1:8000/docs>.

`jobfeed/feed.py` uses only the standard library. If you only want the core tests,
`pip install pytest` is enough; the API tests skip themselves when FastAPI is missing.

## Layout

```
jobfeed/feed.py      cleaning + search (standard library only)
jobfeed/api.py       FastAPI app: /jobs, /health, /docs
data/jobs.json       325 fictional posts (as provided)
tests/test_feed.py   the 3 given tests (unchanged)
tests/test_cleaning.py, tests/test_search.py, tests/test_api.py   my tests
conftest.py          lets plain `pytest -q` import `jobfeed`
render.yaml          one-click deploy on Render
```

## Python API (`jobfeed/feed.py`)

Function names and signatures from the starter are unchanged.

| Function | What it does |
|---|---|
| `load(path=DATA_PATH)` | Reads the JSON file. The default path is resolved from the package, so it works from any folder. |
| `normalize_city(city)` | Trims spaces and maps aliases case-insensitively: `"bangalore"` -> `"Bengaluru"`, `"PUNE"` -> `"Pune"`. |
| `min_years(experience)` | Smallest number of years a post accepts: `"0-2 yrs"` -> `0`, `"5+ years"` -> `5`, `"Fresher"`/`"Internship"` -> `0`, no number -> `None`. |
| `is_fresher(job)` | `True` when the post accepts 0 or 1 years. |
| `canonical_url(url)` | The url without tracking params (`utm_*`, `gclid`, `fbclid`, ...), fragment or trailing `/`. Other params are kept. |
| `dedupe(jobs)` | Removes repeat posts and keeps the first copy. See "Deduplication" below. |
| `clean_feed(jobs)` | Every post once, with cities normalised. New helper; does not modify the input. |
| `fresher_feed(jobs)` | `clean_feed` filtered to `is_fresher`. |
| `search(jobs, city=None, role_contains=None, fresher_only=True)` | Filters the cleaned feed and sorts it newest first (details below). |

### `search()`

```python
from jobfeed.feed import load, search

search(load(), city="Pune", role_contains="analyst")
# [{'id': 'J156', 'title': 'Data Analyst', 'company': 'Acme Labs', 'city': 'Pune',
#   'experience': '0-2 yrs', 'posted_on': '2026-11-13', 'url': 'https://jobs.example.com/156'}]
```

- `city`: both sides go through `normalize_city`, so `"bangalore"`, `"Bangalore "` and `"Bengaluru"` all match.
- `role_contains`: case-insensitive substring of the job title.
- `fresher_only=True` searches the fresher feed (206 posts); `False` searches every post once (300).
- `None`, `""` or spaces for a filter means "no filter".
- Sorted by `posted_on`, newest first. Posts with the same date keep their order in the file.
  A missing or malformed date sorts last instead of raising.

## HTTP API (`jobfeed/api.py`)

### `GET /jobs`

| Query param | Type | Default | Notes |
|---|---|---|---|
| `city` | string, max 60 | none | Same matching as `search(city=...)`. |
| `q` | string, max 100 | none | Text the title must contain (`role_contains`). |
| `fresher_only` | boolean | `true` | `false` includes posts that need 2+ years. |

Response `200`: a JSON array of jobs, newest first. Headers:

- `X-Total-Count`: number of jobs returned.
- `Cache-Control: public, max-age=300`: the data is static.

An unknown city returns `200` with `[]`, not an error. Invalid input, such as
`fresher_only=maybe` or a `q` over 100 characters, returns `422` with FastAPI's error body.

```bash
curl "http://127.0.0.1:8000/jobs?city=Pune&q=analyst"
curl "http://127.0.0.1:8000/jobs?city=bangalore&fresher_only=false"
```

### Other routes

- `GET /health` -> `{"status": "ok", "jobs_loaded": 325}`
- `GET /docs` -> Swagger UI; `GET /openapi.json` -> the schema
- `GET /` -> a short index with an example link

### Configuration

| Env var | Default | Purpose |
|---|---|---|
| `JOBS_PATH` | `data/jobs.json` in the repo | Serve a different JSON file. |
| `PORT` | `8000` | Port when started with `python -m jobfeed.api`. |

The file is read once per process and kept in memory. CORS allows `GET` from any origin,
so a frontend on another domain can call the API.

## Design decisions

### Deduplication

The starter defined a duplicate as "same company + title + city". On the real data that
definition is too broad:

- The only true repeats are 25 reposts with `?utm_source=feed` added to the url
  (half of them with the title in capitals).
- 56 groups of posts share company + title + city but are *different* posts:
  different url, experience and date. Merging them silently drops real jobs, often
  freshers, which is the bug the issue describes.

So the key is company + title + city (case, spaces and city aliases ignored)
**plus** `canonical_url(url)`. That removes exactly the 25 reposts (325 -> 300).
Posts without a url fall back to company + title + city, as in the original docstring.

The trade-off: if two different sites list the same job under different urls, both stay.
If the intended rule is company + title + city only, remove the url from `_dedupe_key`
(one line); all tests in `tests/test_feed.py` pass either way.

### Other choices

- **`min_years` takes the smallest number**, which is what the docstring says ("smallest number of years a post accepts").
- **Fresher means the experience field**, not the title. 17 "Senior Software Engineer" posts are marked
  "Fresher" and stay in the feed. That looks like bad data, but filtering on titles is a guess the spec does not ask for.
- **"Navi Mumbai" -> "Mumbai"** is kept from the starter, although Navi Mumbai is its own city.
  Searching `city=Navi Mumbai` therefore returns Mumbai jobs.
- **FastAPI** over Flask or `http.server`: input validation, 422 errors and `/docs` come for free,
  and the core logic stays dependency-free in `feed.py`.
- **A bare JSON array** for `/jobs`, as the issue asks, with the count in a header so the body stays simple.

## Testing

```bash
pytest -q
```

| File | Covers |
|---|---|
| `tests/test_feed.py` | The 3 given tests, unchanged. |
| `tests/test_cleaning.py` | City trimming, all experience formats in the data, url cleaning, dedupe edge cases, real-data counts (325 -> 300), input not modified. |
| `tests/test_search.py` | The issue's example, sort order and ties, alias/case matching, `fresher_only=False`, blank filters, bad dates, real data. |
| `tests/test_api.py` | `/jobs` (filters, order, count header, empty result, 422s) and `/health`. |

Checked on Python 3.12 (all 25 pass) and on Python 3.9 with only pytest installed
(19 pass, API tests skipped).

## Deployment

`render.yaml` deploys the API on Render's free plan: Render dashboard -> New -> Blueprint ->
pick this repo. Build: `pip install -r requirements.txt`. Start:
`uvicorn jobfeed.api:app --host 0.0.0.0 --port $PORT`. Health check: `/health`.

**Live:** <https://job-feed-api-esmj.onrender.com/jobs?city=Pune&q=analyst>
(docs: <https://job-feed-api-esmj.onrender.com/docs>, health: <https://job-feed-api-esmj.onrender.com/health>).
It runs on Render's free plan, which sleeps when idle, so the first request after a quiet spell can take about a minute.

## Limits

- No pagination: the whole result list is returned (at most 300 jobs here).
- `q` matches the title only, not company or city.
- Data is read once at startup; changing `jobs.json` needs a restart.
- No auth or rate limiting; the data is public and read-only.
