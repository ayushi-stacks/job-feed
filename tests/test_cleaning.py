"""Extra checks for the cleaning helpers (tests/test_feed.py is the given suite)."""
from jobfeed.feed import canonical_url, dedupe, fresher_feed, is_fresher, load, min_years, normalize_city


def job(**kw):
    base = {"company": "Acme Labs", "title": "Data Analyst", "city": "Pune",
            "experience": "Fresher", "posted_on": "2026-11-01", "url": "https://x/1"}
    return dict(base, **kw)


def test_normalize_city_trims_and_collapses_spaces():
    assert normalize_city("  navi   MUMBAI ") == "Mumbai"
    assert normalize_city("new delhi") == "New Delhi"
    assert normalize_city("GURGAON") == "Gurugram"


def test_min_years_formats_in_the_data():
    assert min_years("0 to 1 year") == 0
    assert min_years("2+ years") == 2
    assert min_years("Freshers welcome") == 0
    assert min_years("Internship") == 0
    assert min_years("") is None
    assert min_years(None) is None


def test_is_fresher_boundaries():
    assert is_fresher(job(experience="1-3 years"))
    assert not is_fresher(job(experience="2+ years"))
    assert not is_fresher(job(experience="not mentioned"))


def test_canonical_url_drops_only_tracking_bits():
    assert canonical_url("https://x/1?utm_source=feed&utm_medium=app") == "https://x/1"
    assert canonical_url("HTTPS://X/1/?gclid=abc#apply") == "https://x/1"
    assert canonical_url("https://x/search?id=7&utm_source=a") == "https://x/search?id=7"
    assert canonical_url(None) == ""


def test_dedupe_keeps_first_copy_and_city_aliases_match():
    a = job(city="Bengaluru")
    b = job(city="bangalore", title=" data  analyst ", url="https://x/1?utm_source=feed")
    assert dedupe([a, b]) == [a]


def test_dedupe_keeps_different_posts_with_same_company_title_city():
    a, b = job(url="https://x/1"), job(url="https://x/2")
    assert len(dedupe([a, b])) == 2


def test_dedupe_without_urls_falls_back_to_company_title_city():
    a = {"company": "Acme Labs", "title": "Data Analyst", "city": "Pune"}
    b = {"company": "ACME LABS", "title": "data analyst", "city": "PUNE"}
    assert len(dedupe([a, b])) == 1


def test_real_data_only_the_reposts_are_removed():
    jobs = load()
    assert len(jobs) == 325
    assert len(dedupe(jobs)) == 300          # 25 utm_source reposts gone
    feed = fresher_feed(jobs)
    assert all(is_fresher(j) for j in feed)
    assert len({canonical_url(j["url"]) for j in feed}) == len(feed)


def test_fresher_feed_does_not_modify_input():
    jobs = [job(city="bangalore")]
    fresher_feed(jobs)
    assert jobs[0]["city"] == "bangalore"
