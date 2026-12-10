"""Tiny job feed for freshers. Read data/jobs.json, clean it, and filter it."""
import json, re
from datetime import date
from pathlib import Path
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "jobs.json"

CITY_ALIASES = {"bangalore": "Bengaluru", "gurgaon": "Gurugram", "delhi": "New Delhi", "navi mumbai": "Mumbai"}

# Query params that only say where a click came from, not which post it is.
TRACKING_PARAMS = {"gclid", "fbclid", "igshid", "mc_cid", "mc_eid", "ref", "ref_src"}

def load(path=DATA_PATH):
    with open(path, encoding="utf-8") as f:
        return json.load(f)

def _squash(text):
    """Trim and collapse inner whitespace: '  New   Delhi ' -> 'New Delhi'."""
    return " ".join((text or "").split())

def normalize_city(city):
    c = _squash(city)
    return CITY_ALIASES.get(c.lower(), c.title())

def min_years(experience):
    """Smallest number of years a post accepts. 'Fresher'/'Internship' = 0."""
    e = (experience or "").lower()
    if "fresher" in e or "intern" in e:
        return 0
    nums = re.findall(r"\d+", e)
    return min(int(n) for n in nums) if nums else None

def is_fresher(job):
    """A post is for freshers if it accepts 0 or 1 years."""
    y = min_years(job.get("experience"))
    return y is not None and y <= 1

def canonical_url(url):
    """Same link with tracking params (utm_*, gclid, ...), fragment and trailing '/' removed."""
    if not url:
        return ""
    parts = urlsplit(url.strip())
    query = [(k, v) for k, v in parse_qsl(parts.query, keep_blank_values=True)
             if not k.lower().startswith("utm_") and k.lower() not in TRACKING_PARAMS]
    return urlunsplit((parts.scheme.lower(), parts.netloc.lower(), parts.path.rstrip("/"),
                       urlencode(sorted(query)), ""))

def _dedupe_key(job):
    return (_squash(job.get("company")).lower(), _squash(job.get("title")).lower(),
            normalize_city(job.get("city")), canonical_url(job.get("url")))

def dedupe(jobs):
    """Remove the same post listed twice (same company + title + city at the same link).

    Case, extra spaces, city aliases and tracking params are ignored. The link is part
    of the key because different posts can share company + title + city (56 such groups
    in data/jobs.json); posts without a url fall back to company + title + city.
    The first copy wins.
    """
    seen, out = set(), []
    for j in jobs:
        k = _dedupe_key(j)
        if k not in seen:
            seen.add(k)
            out.append(j)
    return out

def clean_feed(jobs):
    """Every post once, with the city normalised. Does not modify `jobs`."""
    return [dict(j, city=normalize_city(j.get("city"))) for j in dedupe(jobs)]

def fresher_feed(jobs):
    return [j for j in clean_feed(jobs) if is_fresher(j)]

def _posted(job):
    """posted_on as a date for sorting; missing or malformed dates sort last."""
    try:
        return date.fromisoformat(str(job.get("posted_on")).strip())
    except ValueError:
        return date.min

def search(jobs, city=None, role_contains=None, fresher_only=True):
    """Filter the cleaned feed and return it newest first.

    city: matched after normalising both sides ("bangalore" finds "Bengaluru").
    role_contains: case-insensitive substring of the job title.
    fresher_only: True = only posts accepting 0-1 years; False = every post.
    Empty or blank filters are ignored. Posts with the same date keep feed order.
    """
    results = fresher_feed(jobs) if fresher_only else clean_feed(jobs)
    if _squash(city):
        wanted = normalize_city(city)
        results = [j for j in results if j["city"] == wanted]
    if _squash(role_contains):
        needle = _squash(role_contains).lower()
        results = [j for j in results if needle in _squash(j.get("title")).lower()]
    return sorted(results, key=_posted, reverse=True)
