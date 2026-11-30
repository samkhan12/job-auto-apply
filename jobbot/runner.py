import random
import re
import time
from pathlib import Path

import yaml

from .llm import OllamaError
from .sites.base import Blocked
from .sites.indeed import Indeed
from .sites.linkedin import LinkedIn
from .sites.naukri import Naukri

SITE_CLASSES = {"naukri": Naukri, "indeed": Indeed, "linkedin": LinkedIn}


def load_selectors():
    return yaml.safe_load((Path(__file__).parent / "selectors.yaml").read_text(encoding="utf-8"))


def excluded(job, search):
    title, company = job["title"].lower(), job["company"].lower()
    return (any(re.search(rf"\b{re.escape(w.lower())}\b", title)
                for w in search.get("exclude_title_words", []))
            or any(c.lower() in company for c in search.get("exclude_companies", []) if c))


def ask(question):
    return input(f"  {question} [y/N] ").strip().lower() == "y"


def process_job(site, url, cfg, llm, tracker, confirm=ask):
    job = site.details(url)
    if not job["title"] or not job["description"]:
        print(f"  Could not read {url} (update selectors.yaml?)")
        tracker.save(job, "error", reason="page not readable")
        return "error"
    if excluded(job, cfg["search"]):
        tracker.save(job, "skipped", reason="excluded by config")
        return "skipped"
    score, reason = llm.score(cfg["profile"]["summary"], job["title"], job["company"], job["description"])
    print(f"\n  {score:>3}  {job['title']} | {job['company']}\n       {reason}\n       {url}")
    if score < cfg["min_score"]:
        status, note = "skipped", reason
    elif cfg["mode"] == "dry_run":
        status, note = "matched", reason
    elif not site.can_apply():
        status, note = "manual", "external or already applied; open the link yourself"
    else:
        auto = cfg["mode"] == "auto"
        status, note = site.apply((lambda _q: True) if auto else confirm)
    tracker.save(job, status, score, note)
    print(f"       -> {status} {note if status != 'skipped' else ''}")
    return status


def run_site(name, page, cfg, llm, tracker, selectors):
    site = SITE_CLASSES[name](page, selectors[name], cfg)
    search, limit = cfg["search"], cfg["limits"].get(name, 10)
    for keyword in search["keywords"]:
        for location in search["locations"]:
            if tracker.applied_today(name) >= limit:
                print(f"{name}: daily limit of {limit} reached")
                return
            print(f"\n== {name}: '{keyword}' in {location}")
            try:
                urls = site.search(keyword, location, search.get("max_jobs_per_search", 15))
                if not urls:
                    print("  No jobs found (are you logged in? selectors still valid?)")
                for url in urls:
                    if tracker.applied_today(name) >= limit:
                        break
                    if tracker.seen(url):
                        continue
                    try:
                        process_job(site, url, cfg, llm, tracker)
                    except (Blocked, OllamaError):
                        raise
                    except Exception as exc:  # one bad page must not end the run
                        print(f"  Error on {url}: {exc}")
                        tracker.save({"url": url, "site": name}, "error", reason=str(exc)[:300])
                    time.sleep(random.uniform(8, 20))  # keep the load on the site low
            except Blocked as exc:
                print(f"{exc}. Stopping {name}. Use the site manually for a while.")
                return
