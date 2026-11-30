from urllib.parse import urlencode

from .base import WizardSite


class LinkedIn(WizardSite):
    name = "linkedin"

    def search_url(self, keyword, location):
        # f_AL = Easy Apply only, f_TPR = posted in the last 7 days
        query = urlencode({"keywords": keyword, "location": location, "f_AL": "true", "f_TPR": "r604800"})
        return f"https://www.linkedin.com/jobs/search/?{query}"
