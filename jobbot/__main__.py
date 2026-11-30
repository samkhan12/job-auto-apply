import argparse

from playwright.sync_api import sync_playwright

from .config import SITES, load_config
from .llm import Ollama, OllamaError
from .runner import load_selectors, run_site
from .tracker import Tracker


def open_browser(p):
    # A persistent profile keeps your logins, so no password is ever stored in the project.
    return p.chromium.launch_persistent_context(".browser-profile", headless=False, viewport=None)


def main():
    parser = argparse.ArgumentParser(prog="jobbot")
    parser.add_argument("command", choices=["check", "login", "run", "report"])
    parser.add_argument("--config", default="config.yaml")
    parser.add_argument("--site", choices=SITES, help="only this site")
    parser.add_argument("--mode", choices=["dry_run", "review", "auto"])
    args = parser.parse_args()

    if args.command == "report":
        print(f"{Tracker().export()} rows written to data/applications.csv")
        return
    cfg = load_config(args.config)
    cfg["mode"] = args.mode or cfg["mode"]
    sites = [args.site] if args.site else cfg["sites"]
    selectors = load_selectors()
    llm = Ollama(cfg["ollama"]["url"], cfg["ollama"]["model"])

    try:
        if args.command != "login":
            llm.check()
        if args.command == "check":
            print("Ollama and config are OK.")
            return
        with sync_playwright() as p:
            context = open_browser(p)
            page = context.pages[0] if context.pages else context.new_page()
            if args.command == "login":
                for name in sites:
                    page.goto(selectors[name]["login_url"])
                    input(f"Log in to {name} in the browser, then press Enter... ")
            else:
                tracker = Tracker()
                print(f"Mode: {cfg['mode']}")
                for name in sites:
                    run_site(name, page, cfg, llm, tracker, selectors)
                tracker.export()
                print("\nDone. See data/applications.csv")
            context.close()
    except OllamaError as exc:
        raise SystemExit(str(exc))
    except KeyboardInterrupt:
        print("\nStopped.")


if __name__ == "__main__":
    main()
