from urllib.parse import urljoin, urlsplit, urlunsplit

from ..forms import fill_form

BLOCK_WORDS = ("captcha", "verify you are human", "security verification", "unusual activity",
               "additional verification required")


class Blocked(RuntimeError):
    """The site showed a verification check. The bot stops and never tries to bypass it."""


class Site:
    name = ""
    tracking_params = True  # drop query strings from job URLs

    def __init__(self, page, selectors, cfg):
        self.page, self.sel, self.cfg = page, selectors, cfg

    def search_url(self, keyword, location):
        raise NotImplementedError

    def goto(self, url):
        self.page.goto(url, wait_until="domcontentloaded", timeout=60000)
        self.page.wait_for_timeout(3000)
        self.check_blocked()

    def check_blocked(self):
        url = self.page.url.lower()
        heading = " ".join(self.page.locator("h1, h2, title").all_text_contents()).lower()
        if "checkpoint" in url or "captcha" in url or any(w in heading for w in BLOCK_WORDS):
            raise Blocked(f"{self.name}: verification page shown")

    def clean_url(self, href):
        full = urljoin(self.page.url, href)
        if not self.tracking_params:
            return full
        parts = urlsplit(full)
        return urlunsplit((parts.scheme, parts.netloc, parts.path, "", ""))

    def search(self, keyword, location, limit):
        self.goto(self.search_url(keyword, location))
        links = self.page.locator(self.sel["job_links"])
        urls = []
        for i in range(links.count()):
            href = links.nth(i).get_attribute("href")
            if href:
                url = self.clean_url(href)
                if url not in urls:
                    urls.append(url)
        return urls[:limit]

    def _text(self, key):
        loc = self.page.locator(self.sel[key])
        return loc.first.inner_text().strip() if loc.count() else ""

    def details(self, url):
        self.goto(url)
        return {"url": url, "site": self.name, "title": self._text("title"),
                "company": self._text("company"), "description": self._text("description")}

    def can_apply(self):
        """True only for on-site applications; external company sites are left to you."""
        button = self.page.locator(self.sel["apply"])
        return button.count() > 0 and button.first.is_visible()

    def succeeded(self):
        try:
            self.page.locator(self.sel["success"]).first.wait_for(timeout=8000)
            return True
        except Exception:
            return False


class WizardSite(Site):
    """Multi-step application forms (LinkedIn Easy Apply, Indeed Apply)."""

    def apply(self, confirm):
        before = len(self.page.context.pages)
        self.page.locator(self.sel["apply"]).first.click()
        self.page.wait_for_timeout(2500)
        original = self.page
        if len(self.page.context.pages) > before:
            self.page = self.page.context.pages[-1]
        try:
            return self._steps(confirm)
        finally:
            if self.page is not original:
                self.page.close()
                self.page = original

    def _steps(self, confirm):
        for _ in range(10):
            self.check_blocked()
            form = self.page.locator(self.sel["form"]).first
            if not form.count():
                return "manual", "application form not found"
            missing = fill_form(form, self.cfg["answers"], self.cfg.get("resume_path"))
            if missing:
                return "manual", "unanswered: " + "; ".join(missing)[:300]
            submit = self.page.locator(self.sel["submit"])
            if submit.count() and submit.first.is_visible():
                if not confirm("Check the form in the browser. Submit it?"):
                    return "declined", "not submitted by you"
                submit.first.click()
                if self.succeeded():
                    return "applied", ""
                return "unverified", "clicked submit but saw no confirmation"
            nxt = self.page.locator(self.sel["next"])
            if not (nxt.count() and nxt.first.is_visible()):
                return "manual", "no Next or Submit button"
            nxt.first.click()
            self.page.wait_for_timeout(1500)
        return "manual", "form did not finish after 10 steps"
