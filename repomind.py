import sys
from dotenv import load_dotenv
load_dotenv()

from repomind.fetch import fetch_repo
from repomind.chunk import chunk_files
from repomind.embed import embed_and_store
from repomind.chat import chat

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python repomind.py https://github.com/owner/repo")
        sys.exit(1)

    parts = sys.argv[1].rstrip("/").split("/")
    owner, repo = parts[-2], parts[-1]

    print(f"Fetching... ", end="", flush=True)
    files = fetch_repo(owner, repo)
    print(f"{len(files)} files")

    print("Chunking... ", end="", flush=True)
    chunks = chunk_files(files)
    print(f"{len(chunks)} chunks")

    print("Embedding... ", end="", flush=True)
    collection = embed_and_store(chunks, owner, repo)
    print(f"Ready. ({len(files)} files)")

    chat(collection, owner, repo)
