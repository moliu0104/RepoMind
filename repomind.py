import os, shutil, sys
from dotenv import load_dotenv
load_dotenv()

from rich.console import Console
from rich.rule import Rule
from repomind.fetch import fetch_repo
from repomind.chunk import chunk_files
from repomind.embed import embed_and_store
from repomind.chat import chat

console = Console()

if __name__ == "__main__":
    if len(sys.argv) < 2:
        console.print("[red]Usage:[/red] python repomind.py https://github.com/owner/repo")
        sys.exit(1)

    url = sys.argv[1].rstrip("/")
    if url.endswith(".git"):
        url = url[:-4]
    parts = url.split("/")
    owner, repo = parts[-2], parts[-1]

    console.print(f"Fetching {owner}/{repo}...", end="")
    files = fetch_repo(owner, repo)
    console.print(f"{len(files)} files")

    console.print(f"Chunking...", end="")
    chunks = chunk_files(files)
    console.print(f"{len(chunks)} chunks")

    console.print(f"Embedding...", end="")
    collection = embed_and_store(chunks, owner, repo)
    console.print(f"done")

    db_path = os.path.expanduser(f"~/.repomind/{owner}-{repo}")
    try:
        chat(collection, owner, repo)
    finally:
        shutil.rmtree(db_path, ignore_errors=True)
