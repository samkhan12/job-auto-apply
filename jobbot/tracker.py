import csv
import sqlite3
from datetime import date, datetime
from pathlib import Path

COLUMNS = ["url", "site", "title", "company", "score", "reason", "status", "updated"]
# Jobs in these states are never processed again.
FINAL = ("applied", "unverified", "skipped", "manual")


class Tracker:
    def __init__(self, path="data/jobs.db"):
        if path != ":memory:":
            Path(path).parent.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(path)
        self.db.execute("CREATE TABLE IF NOT EXISTS jobs (url TEXT PRIMARY KEY, site TEXT, "
                        "title TEXT, company TEXT, score INTEGER, reason TEXT, status TEXT, updated TEXT)")

    def seen(self, url):
        row = self.db.execute("SELECT status FROM jobs WHERE url=?", (url,)).fetchone()
        return bool(row) and row[0] in FINAL

    def save(self, job, status, score=None, reason=""):
        self.db.execute("INSERT OR REPLACE INTO jobs VALUES (?,?,?,?,?,?,?,?)", (
            job["url"], job["site"], job.get("title", ""), job.get("company", ""),
            score, reason, status, datetime.now().isoformat(timespec="seconds")))
        self.db.commit()

    def applied_today(self, site):
        return self.db.execute(
            "SELECT COUNT(*) FROM jobs WHERE site=? AND status IN ('applied','unverified') "
            "AND updated LIKE ?", (site, f"{date.today().isoformat()}%")).fetchone()[0]

    def export(self, path="data/applications.csv"):
        rows = self.db.execute("SELECT * FROM jobs ORDER BY updated DESC").fetchall()
        with open(path, "w", newline="", encoding="utf-8-sig") as f:
            writer = csv.writer(f)
            writer.writerow(COLUMNS)
            for row in rows:
                # stop spreadsheet formula injection from scraped text
                writer.writerow([f"'{v}" if isinstance(v, str) and v[:1] in "=+-@" else v for v in row])
        return len(rows)
