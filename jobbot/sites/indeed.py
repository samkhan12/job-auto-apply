from urllib.parse import parse_qs, urlencode, urlsplit

from .base import WizardSite


class Indeed(WizardSite):
    name = "indeed"
    tracking_params = False

    def search_url(self, keyword, location):
        query = urlencode({"q": keyword, "l": location, "fromage": 7})
        return f"https://{self.cfg['indeed_domain']}/jobs?{query}"

    def clean_url(self, href):
        full = super().clean_url(href)
        jk = parse_qs(urlsplit(full).query).get("jk")
        return f"https://{self.cfg['indeed_domain']}/viewjob?jk={jk[0]}" if jk else full
