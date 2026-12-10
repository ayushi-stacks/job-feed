from jobfeed.feed import load, search


def job(id, posted_on, **kw):
    base = {"id": id, "company": "Acme Labs", "title": "Data Analyst", "city": "Pune",
            "experience": "Fresher", "posted_on": posted_on, "url": "https://x/" + id}
    return dict(base, **kw)


JOBS = [
    job("1", "2026-11-01"),
    job("2", "2026-11-20", city="PUNE", title="Business Analyst"),
    job("3", "2026-11-10", city="bangalore", title="Backend Engineer"),
    job("4", "2026-11-15", experience="3-5 years"),
    job("5", "2026-11-20", city="Pune", title="Marketing Intern"),
    job("6", "2026-11-05", url="https://x/1?utm_source=feed", title="DATA ANALYST"),  # repost of 1
]


def ids(results):
    return [j["id"] for j in results]


def test_example_from_issue_city_and_query():
    assert ids(search(JOBS, city="Pune", role_contains="analyst")) == ["2", "1"]


def test_newest_first_and_ties_keep_feed_order():
    assert ids(search(JOBS)) == ["2", "5", "3", "1"]


def test_city_is_case_and_alias_insensitive():
    assert ids(search(JOBS, city="Bengaluru")) == ["3"]
    assert ids(search(JOBS, city="  BANGALORE ")) == ["3"]
    assert search(JOBS, city="Bengaluru")[0]["city"] == "Bengaluru"


def test_fresher_only_false_includes_experienced_posts():
    assert "4" not in ids(search(JOBS))
    assert ids(search(JOBS, fresher_only=False)) == ["2", "5", "4", "3", "1"]


def test_blank_filters_are_ignored_and_unknown_city_is_empty():
    assert ids(search(JOBS, city="", role_contains="  ")) == ids(search(JOBS))
    assert search(JOBS, city="Mars") == []


def test_bad_or_missing_dates_sort_last():
    jobs = [job("a", None), job("b", "not a date"), job("c", "2026-11-02")]
    assert ids(search(jobs)) == ["c", "a", "b"]


def test_real_data():
    jobs = load()
    results = search(jobs, city="pune", role_contains="ANALYST")
    assert results and all(j["city"] == "Pune" and "analyst" in j["title"].lower() for j in results)
    everything = search(jobs, fresher_only=False)
    assert len(everything) == 300
    dates = [j["posted_on"] for j in everything]
    assert dates == sorted(dates, reverse=True)
