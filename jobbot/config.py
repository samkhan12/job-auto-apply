from pathlib import Path

import yaml

MODES = ("dry_run", "review", "auto")
SITES = ("naukri", "indeed", "linkedin")


def load_config(path="config.yaml"):
    p = Path(path)
    if not p.exists():
        raise SystemExit(f"{path} not found. Copy config.example.yaml to config.yaml and edit it.")
    cfg = yaml.safe_load(p.read_text(encoding="utf-8")) or {}
    cfg.setdefault("mode", "review")
    cfg.setdefault("min_score", 70)
    cfg.setdefault("sites", list(SITES))
    cfg.setdefault("limits", {})
    cfg.setdefault("answers", [])
    cfg.setdefault("indeed_domain", "in.indeed.com")
    if cfg["mode"] not in MODES:
        raise SystemExit(f"mode must be one of {MODES}")
    unknown = set(cfg["sites"]) - set(SITES)
    if unknown:
        raise SystemExit(f"Unknown sites: {unknown}")
    for key in ("ollama", "search", "profile"):
        if key not in cfg:
            raise SystemExit(f"Missing '{key}' section in {path}")
    return cfg
