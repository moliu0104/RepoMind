# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this is

**repomind v2** — a RAG-powered CLI that fetches any public GitHub repo via the API (no `git clone`), embeds the files locally, and lets you ask natural language questions answered with file:line citations.

```
repomind                                        # interactive — prompts for URL
repomind (then) repo > https://github.com/owner/repo
repomind (then) repo > https://github.com/owner/repo.git  # .git suffix stripped automatically
```

## Setup

```bash
conda activate repomind
pip install -r requirements.txt
pip install -e .         # registers the `repomind` CLI command
```

No `.env` needed — API key is entered once via the setup wizard and stored in `~/.repomind/config.json`.

## Running

```bash
repomind
```

On first run, a setup wizard asks for provider, model, API key, and whether to enable extended thinking. Config is saved to `~/.repomind/config.json` and never deleted.

## Architecture

### Pipeline (unchanged from v1 — do not touch these files)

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

### v2 layer (new files — these wrap the pipeline)

| Module | Responsibility |
|---|---|
| `repomind/main.py` | Entry point — outer `repo >` loop, URL handling, slash command dispatch, cleanup |
| `repomind/config.py` | `load_config()`, `save_config()`, `run_setup_wizard()` — reads/writes `~/.repomind/config.json` |
| `repomind/session.py` | Session state — `make_entry()`, `show_repo_picker()` with questionary arrow-key menu |
| `repomind/ui.py` | Shared `Console`, theme, helper print functions |
| `pyproject.toml` | Declares `repomind` CLI entry point → `repomind.main:main` |

## Slash commands

Available at both `repo >` prompt and inside a chat session:

| Command | Action |
|---|---|
| `/help` | List all commands |
| `/setup` | Re-run full setup wizard |
| `/config` | Interactive settings panel — toggle extended thinking, view masked key |
| `/repo` | Arrow-key picker to switch between repos indexed this session (instant, no re-fetch) |
| `/clear` | Clear terminal |
| `exit` | Inside chat → back to `repo >`; at `repo >` → quit |

## Config — ~/.repomind/config.json

Stores: `provider`, `model`, `api_key`, `extended_thinking` (bool). **Never deleted.**

## Extended thinking

Controlled by the `REPOMIND_THINKING` env var (`1`/`0`) set from config at startup.
- On: `thinking={"type": "enabled", "budget_tokens": 10000}`, `max_tokens=16000`
- Off: no `thinking` param, `max_tokens=8192`

Toggle via `/config` without restarting.

## Data lifecycle

| Data | Location | Deleted when |
|---|---|---|
| `config.json` | `~/.repomind/config.json` | Never |
| ChromaDB collections | `~/.repomind/{owner}-{repo}/` | Program exits (try/finally) |
| Session list | Memory only | Program exits |

## Key constraints

- No async — everything is synchronous
- No local index caching / re-index diffing
- GitHub fetching only — no `git clone`, no private repos
- Files filtered at fetch time: skips `node_modules`, `.git`, `dist`, lock files, binaries, files > 100 KB; caps at 500 files sorted by size ASC
- `TQDM_DISABLE=1` suppresses sentence-transformers progress bars
