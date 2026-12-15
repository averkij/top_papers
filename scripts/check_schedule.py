"""Dispatch at most one HFDay rebuild for the latest due UTC time today."""

import json
import subprocess
from datetime import datetime, timezone


def latest_slot(now):
    hours = (1, 7, 13, 19) if now.weekday() < 5 else (7, 19)
    for hour in reversed(hours):
        slot = now.replace(hour=hour, minute=37, second=0, microsecond=0)
        if slot <= now:
            return slot
    # main.py builds today's feed, so never replay yesterday's missed slots.
    return None


def gh_json(*args):
    return json.loads(subprocess.check_output(["gh", *args]))


def check_schedule(now):
    slot = latest_slot(now)
    if slot is None:
        print("Before today's first review.")
        return

    runs = gh_json("run", "list", "--workflow", "make_page.yml", "--branch", "main",
                   "--json", "status")
    if any(run["status"] != "completed" for run in runs):
        print("A review is already queued or running.")
        return

    # Read live main after checking active runs. A delayed tick's event SHA
    # can predate the latest review, and unrelated pushes don't count.
    feed = gh_json("api", "repos/{owner}/{repo}/contents/hf_papers.json?ref=main",
                   "-H", "Accept: application/vnd.github.raw+json")
    generated = datetime.strptime(feed["time_utc"], "%Y-%m-%d %H:%M").replace(tzinfo=timezone.utc)
    print(f"Latest review: {generated}. Target: {slot}.")
    if generated < slot:
        subprocess.run(["gh", "workflow", "run", "make_page.yml", "--ref", "main"], check=True)


if __name__ == "__main__":
    check_schedule(datetime.now(timezone.utc))
