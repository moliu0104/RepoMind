from datetime import datetime

import questionary
from repomind.ui import console, print_hint


def make_entry(url: str, owner: str, repo: str, collection):
    return {
        "url":        url,
        "owner":      owner,
        "repo":       repo,
        "collection": collection,
        "indexed_at": datetime.now(),
    }


def _time_ago(dt: datetime) -> str:
    secs = int((datetime.now() - dt).total_seconds())
    if secs < 60:
        return f"{secs}s ago"
    if secs < 3600:
        return f"{secs // 60}m ago"
    return f"{secs // 3600}h ago"


_CANCEL = "— cancel —"


def show_repo_picker(sessions: list, current_idx: int) -> int | None:
    """
    Arrow-key menu of indexed repos. Returns the chosen index or None to cancel.
    """
    if not sessions:
        print_hint("No repos indexed this session yet.")
        return None

    choices = [
        f"{s['owner']}/{s['repo']}  {_time_ago(s['indexed_at'])}"
        + (" ← current" if i == current_idx else "")
        for i, s in enumerate(sessions)
    ] + [_CANCEL]

    console.print()
    picked = questionary.select("  Switch to:", choices=choices).ask()
    console.print()

    if picked is None or picked == _CANCEL:
        return None

    return choices.index(picked)
