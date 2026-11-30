"""Runs the real apply flow against a local fake job page (no job site is touched)."""
from pathlib import Path

import pytest
from playwright.sync_api import sync_playwright

from jobbot.runner import process_job
from jobbot.sites.base import WizardSite
from jobbot.tracker import Tracker

URL = (Path(__file__).parent / "pages" / "job.html").resolve().as_uri()
SEL = {"title": "h1", "company": ".co", "description": "#desc", "apply": "#apply",
       "form": "div[role=dialog]", "next": "button:has-text('Next')",
       "submit": "button:has-text('Submit application')", "success": "text=/application submitted/i"}
ANSWERS = [{"match": ["total", "experience"], "answer": "9"},
           {"match": ["relocate"], "answer": "Yes"},
           {"match": ["selenium"], "answer": "Yes"}]


class FakeLLM:
    def __init__(self, score):
        self.value = score

    def score(self, *_):
        return self.value, "test"


@pytest.fixture(scope="module")
def page():
    with sync_playwright() as p:
        browser = p.chromium.launch()
        yield browser.new_page()
        browser.close()


@pytest.mark.parametrize("score,mode,answers,approve,expected", [
    (90, "review", ANSWERS, True, "applied"),
    (90, "review", ANSWERS, False, "declined"),
    (90, "auto", ANSWERS, False, "applied"),
    (90, "review", [], True, "manual"),
    (90, "dry_run", ANSWERS, True, "matched"),
    (20, "auto", ANSWERS, True, "skipped"),
])
def test_flow(page, score, mode, answers, approve, expected):
    cfg = {"mode": mode, "min_score": 70, "answers": answers, "search": {},
           "profile": {"summary": "QA"}}
    site = WizardSite(page, SEL, cfg)
    site.name = "linkedin"
    result = process_job(site, URL, cfg, FakeLLM(score), Tracker(":memory:"), confirm=lambda _q: approve)
    assert result == expected
