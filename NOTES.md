1. **Broke before any test ran:** plain `pytest -q` could not import `jobfeed` (only `tests/` was on the path). Added an empty root `conftest.py`.
2. **Broke:** `min_years` took the *last* number ("0-2 yrs" -> 2, "1-3 years" -> 3), so those freshers were dropped. Now takes the smallest.
3. **Broke:** city aliases were looked up case-sensitively ("Bangalore" stayed "Bangalore"). Now lower-cased and trimmed first.
4. **Broke:** `dedupe` compared raw strings. Now ignores case, extra spaces, city aliases and tracking params (`utm_*`, `gclid`...).
5. **Changed on purpose:** the dedupe key also includes the cleaned url. Company + title + city alone merges 56 groups of *different* posts in the data; the only real repeats are the 25 `utm_source` reposts. Result: 325 -> 300 posts, fresher feed 132 -> 206. If you expect company + title + city alone, it is one line in `_dedupe_key`.
6. **Added:** `search()` in `feed.py` and `GET /jobs?city=&q=&fresher_only=` (FastAPI), newest first, 422 on bad input; 22 new tests.
7. **Threw away:** dropping "Senior ..." titles marked "Fresher" (17 in the feed): looks like bad data, but the spec judges by experience, not title.
8. **Threw away:** pagination, and a zero-dependency `http.server` version (FastAPI gave input checks and `/docs` for free). Kept "navi mumbai" -> "Mumbai" as given, though it is a separate city.
9. **Live:** https://job-feed-api-esmj.onrender.com/jobs?city=Pune&q=analyst (Render free plan: first request after idling can take ~1 min). **Not done:** auth, rate limiting.
