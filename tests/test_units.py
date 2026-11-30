import pytest

from jobbot.answers import find_answer, pick_option
from jobbot.llm import parse_score
from jobbot.runner import excluded
from jobbot.tracker import Tracker

BANK = [{"match": ["total", "experience"], "answer": "9"},
        {"match": ["selenium"], "answer": "6"},
        {"match": ["notice period"], "answer": ""}]


def test_answers_only_from_bank():
    assert find_answer("Total years of experience?", BANK) == "9"
    assert find_answer("Years of experience with Selenium?", BANK) == "6"
    assert find_answer("What is your notice period?", BANK) is None
    assert find_answer("Total experience in Java?", BANK) is None


def test_pick_option_is_exact():
    assert pick_option("yes", ["Select", "Yes", "No"]) == "Yes"
    assert pick_option("no", ["Not sure"]) is None


def test_parse_score():
    assert parse_score('{"score": 140, "reason": "x"}') == (100, "x")
    with pytest.raises(ValueError):
        parse_score("not json")


def test_tracker_limits_and_dedupe(tmp_path):
    t = Tracker(":memory:")
    job = {"url": "u1", "site": "naukri", "title": "=cmd", "company": "c"}
    t.save(job, "declined")
    assert not t.seen("u1")
    t.save(job, "applied", 90)
    assert t.seen("u1") and t.applied_today("naukri") == 1
    out = tmp_path / "a.csv"
    t.export(out)
    assert "'=cmd" in out.read_text(encoding="utf-8-sig")


def test_excluded():
    search = {"exclude_title_words": ["intern"], "exclude_companies": ["Acme"]}
    assert excluded({"title": "QA Intern", "company": "x"}, search)
    assert excluded({"title": "QA Lead", "company": "ACME Ltd"}, search)
    assert not excluded({"title": "QA Lead", "company": "x"}, search)
    assert not excluded({"title": "Internal Tools QA Lead", "company": "x"}, search)
