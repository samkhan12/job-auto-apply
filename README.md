# Job Auto Apply (Naukri, Indeed, LinkedIn) with Ollama

Searches jobs, scores each one against your profile with a free local AI model,
and applies to the good matches. Runs on your own computer.

## Read first
Job sites restrict automated tools in their terms. LinkedIn explicitly prohibits them
([help page](https://www.linkedin.com/help/linkedin/answer/a1341387)), and your account
can be restricted or closed. Use at your own risk, keep limits low and prefer `review` mode.
Consider `dry_run` for LinkedIn and applying by hand from the report.
The bot does not bypass CAPTCHAs or hide itself; it stops when a site asks for verification.

## Setup
1. Install Python 3.10+ and [Ollama](https://ollama.com/download).
2. Run:

```bash
ollama pull llama3.2
python -m venv .venv
.venv\Scripts\activate          # Windows
source .venv/bin/activate       # macOS / Linux
pip install -r requirements.txt
python -m playwright install chromium
```

3. Copy `config.example.yaml` to `config.yaml`. Fill in your profile and screening answers.
4. Put your resume at `resume.pdf`.

## Use
```bash
python -m jobbot check                       # Ollama and config OK?
python -m jobbot login                       # log in once, by hand
python -m jobbot run --mode dry_run          # score only, apply to nothing
python -m jobbot run --site naukri           # review mode: asks before applying
python -m jobbot report                      # data/applications.csv
```

## Statuses
| Status | Meaning |
|---|---|
| applied | The site confirmed the application |
| unverified | Submit was clicked but no confirmation seen: check it |
| manual | External site or unanswered question: apply yourself |
| matched | Good match found in dry_run (applied on a later non-dry run) |
| skipped | Low score or excluded |
| declined / error | You said no, or the page failed; retried next run |

## How it decides
- Ollama only scores jobs. Screening answers come only from `config.yaml`, so nothing is made up.
- A required question with no answer means the job is not submitted.
- Resume upload and pre-filled fields: check them in `review` mode before submitting.

## Fixing broken selectors
Sites change their pages often. Edit `jobbot/selectors.yaml`.
Inspect elements with `python -m playwright codegen <url>`.

## Tests
`pytest` runs unit tests and the apply flow against a local fake page.

## Privacy
`config.yaml`, resumes, `data/` and `.browser-profile/` (your logins) are git-ignored. Never commit them.
