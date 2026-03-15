# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this is

**repomind** — a RAG-powered CLI that fetches any public GitHub repo via the API (no `git clone`), embeds the files locally, and lets you ask natural language questions answered with file:line citations.

```
python repomind.py https://github.com/owner/repo
python repomind.py https://github.com/owner/repo.git  # .git suffix is stripped automatically
```

## Setup

```bash
conda activate repomind
pip install -r requirements.txt
```

Copy `.env` and fill in at least one key:
```
ANTHROPIC_API_KEY=sk-ant-...
OPENAI_API_KEY=sk-proj-...
```

Provider is auto-detected: `ANTHROPIC_API_KEY` takes precedence over `OPENAI_API_KEY`.

## Running

```bash
python repomind.py https://github.com/expressjs/express
```

The CLI fetches, chunks, embeds, then drops into a chat loop. Type `exit`, `quit`, or `q` to leave. The ChromaDB collection is automatically deleted on exit (including crashes and Ctrl+C).

## Architecture

The pipeline is a straight sequence of plain functions — no classes, no async:

```
fetch_repo() → chunk_files() → embed_and_store() → chat()
                                                       └── retrieve() on each turn
```

| Module | Responsibility |
|---|---|
| `repomind/fetch.py` | GitHub Trees API + parallel raw content fetch (`ThreadPoolExecutor`) |
| `repomind/chunk.py` | Splits file content into 1600-char chunks (~400 tokens) with 200-char overlap |
| `repomind/embed.py` | Embeds chunks with `all-MiniLM-L6-v2`, upserts into ChromaDB |
| `repomind/retrieve.py` | Embeds the query, returns top-k chunks from ChromaDB |
| `repomind/chat.py` | REPL loop — retrieves context, builds prompt, calls LLM, maintains last-6-turn history |
| `repomind.py` | Entry point only — wires the pipeline together |

**ChromaDB collections** are written to `~/.repomind/{owner}-{repo}/` and deleted via `shutil.rmtree` in a `try/finally` block in `repomind.py` when the session ends.

**The embedding model is loaded fresh on every `embed_and_store()` and `retrieve()` call** — a known inefficiency if you extend this.

## Chat UI (rich)

- Uses `rich` for all terminal output (`Console`, `Markdown`, `Rule`)
- **Claude**: streams responses via `client.messages.stream()` with extended thinking enabled (`budget_tokens=10000`). Thinking blocks stream in real-time (dim), then the full answer renders as `Markdown`.
- **OpenAI**: non-streaming, answer rendered as `Markdown` after the full response.
- Session header shows `owner/repo` + provider label between two `Rule` separators.
- A `Rule` separator is printed after each turn.

## Key constraints (from PRD)

- No async — everything is synchronous
- No local index caching / re-index diffing
- GitHub fetching only — no `git clone`, no private repos
- Files filtered at fetch time: skips `node_modules`, `.git`, `dist`, lock files, binaries, files > 100 KB; caps at 500 files sorted by size ASC
