"""Decide whether a scheduled run should scrape.

The backup cron scrapes only when today's (US Eastern) run hasn't already
succeeded for at least one store. Manual runs always scrape. Writes
``scrape=true|false`` to ``$GITHUB_OUTPUT``.
"""

import json
import os
from datetime import datetime
from zoneinfo import ZoneInfo

PRIMARY_CRON = "23 10 * * *"


def should_scrape(event, schedule, health, today):
    if event != "schedule" or schedule == PRIMARY_CRON:
        return True
    for run in health.get("runs", []):
        if run.get("date") == today and any(s.get("ok") for s in run.get("stores", {}).values()):
            return False
    return True


def main():
    try:
        with open("data/health.json") as fh:
            health = json.load(fh)
    except (OSError, ValueError):
        health = {}
    today = datetime.now(ZoneInfo("America/New_York")).date().isoformat()
    go = should_scrape(os.environ.get("EVENT_NAME", ""), os.environ.get("EVENT_SCHEDULE", ""), health, today)
    print(f"scrape={'true' if go else 'false'}")
    out = os.environ.get("GITHUB_OUTPUT")
    if out:
        with open(out, "a") as fh:
            fh.write(f"scrape={'true' if go else 'false'}\n")


if __name__ == "__main__":
    main()
