import re
from urllib.parse import urlencode

from .base import Site


def slug(text):
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


class Naukri(Site):
    name = "naukri"

    def search_url(self, keyword, location):
        query = urlencode({"k": keyword, "l": location, "jobAge": 7})
        return f"https://www.naukri.com/{slug(keyword)}-jobs-in-{slug(location)}?{query}"

    def apply(self, confirm):
        # Naukri's Apply button submits at once, so confirm BEFORE clicking it.
        if not confirm("Apply to this job on Naukri?"):
            return "declined", "not applied by you"
        self.page.locator(self.sel["apply"]).first.click()
        self.page.wait_for_timeout(3000)
        self.check_blocked()
        questions = self.page.locator(self.sel["questionnaire"])
        if questions.count() and questions.first.is_visible():
            if self.cfg["mode"] == "review":
                input("  Naukri is asking questions. Answer them in the browser, then press Enter... ")
            else:
                return "manual", "questionnaire needs your answers"
        if self.succeeded():
            return "applied", ""
        return "unverified", "clicked Apply but saw no confirmation"
