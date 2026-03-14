import os, requests
from concurrent.futures import ThreadPoolExecutor

GITHUB_TOKEN = os.getenv("GITHUB_TOKEN")
SKIP_DIRS = {"node_modules", ".git", "dist"}
SKIP_EXTS = {".png", ".jpg", ".gif", ".ico", ".svg", ".woff", ".woff2",
             ".ttf", ".zip", ".gz", ".tar", ".bin", ".exe", ".pdf"}


def fetch_repo(owner, repo):
    hdrs = {"Authorization": f"token {GITHUB_TOKEN}"} if GITHUB_TOKEN else {}
    url = f"https://api.github.com/repos/{owner}/{repo}/git/trees/HEAD?recursive=1"
    tree = requests.get(url, headers=hdrs).json().get("tree", [])

    files = [
        f for f in tree
        if f["type"] == "blob"
        and f["size"] <= 100_000
        and not any(p in SKIP_DIRS for p in f["path"].split("/"))
        and not any(f["path"].endswith(e) for e in SKIP_EXTS)
        and "lock" not in f["path"].lower()
    ]

    if len(files) > 500:
        print(f"Warning: {len(files)} files found, capping at 500 by size.")
        files = sorted(files, key=lambda f: f["size"])[:500]

    def fetch_one(f):
        r = requests.get(
            f"https://raw.githubusercontent.com/{owner}/{repo}/HEAD/{f['path']}",
            headers=hdrs,
        )
        return {"path": f["path"], "content": r.text} if r.ok else None

    with ThreadPoolExecutor(max_workers=10) as ex:
        return [r for r in ex.map(fetch_one, files) if r]
