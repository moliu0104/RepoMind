# RepoMind

A RAG-powered CLI that lets you ask natural language questions about any public GitHub repo — with file path citations in every answer.

```
$ python repomind.py https://github.com/expressjs/express
Fetching expressjs/express... 212 files
Chunking... 548 chunks
Embedding... done

──────────────────────────────────────────
  expressjs/express  claude
──────────────────────────────────────────

> How is routing implemented?

── ◆ thinking ────────────────────────────
The user is asking about routing internals...
──────────────────────────────────────────

Routing uses a **Layer** system. Each `Route` is an isolated middleware
stack defined in `lib/router/layer.js`. The `Router` matches paths and
delegates to `Route` instances in `lib/router/index.js`...

──────────────────────────────────────────
```

## Demo

> Coming soon

## How it works

1. **Fetch** — pulls the repo file tree via GitHub Trees API (no `git clone`), fetches raw content in parallel
2. **Chunk** — splits files into ~400-token chunks with overlap
3. **Embed** — encodes chunks locally with `all-MiniLM-L6-v2` and stores in ChromaDB
4. **Chat** — on each question, retrieves the top relevant chunks and sends them as context to the LLM
5. **Cleanup** — ChromaDB collection is deleted automatically when the session ends

Claude responses use **extended thinking** — the reasoning process streams live in the terminal before the final answer.

## Setup

**1. Clone and create the environment**
```bash
git clone https://github.com/moliu0104/RepoMind.git
cd RepoMind
conda create -n repomind python -y
conda activate repomind
pip install -r requirements.txt
```

**2. Add your API key**

Copy `.env.example` to `.env` and fill in at least one key:
```
ANTHROPIC_API_KEY=sk-ant-...
OPENAI_API_KEY=sk-proj-...
```

If both are set, Claude is used. If only OpenAI is set, `gpt-4o` is used.

Optionally set `GITHUB_TOKEN` to raise the GitHub API rate limit from 60 to 5,000 requests/hr.

## Usage

**Local**
```bash
conda activate repomind
python repomind.py https://github.com/owner/repo
python repomind.py https://github.com/owner/repo.git  # .git suffix works too
```

**Docker**
```bash
# Build (embedding model is baked in — ~90MB extra, no network needed at runtime)
docker build -t repomind .

# Run with Claude
docker run -it -e ANTHROPIC_API_KEY=sk-ant-... repomind https://github.com/owner/repo

# Run with OpenAI
docker run -it -e OPENAI_API_KEY=sk-proj-... repomind https://github.com/owner/repo

# Optional: raise GitHub API rate limit
docker run -it -e ANTHROPIC_API_KEY=sk-ant-... -e GITHUB_TOKEN=ghp_... repomind https://github.com/owner/repo
```

Type `exit`, `quit`, or `q` to end the session.

## Stack

| Component | Library |
|---|---|
| Embeddings | `sentence-transformers` — `all-MiniLM-L6-v2` (local, free) |
| Vector DB | ChromaDB (local, persisted at `~/.repomind/`) |
| LLM | Anthropic Claude (`claude-sonnet-4-6`) or OpenAI (`gpt-4o`) |
| Terminal UI | `rich` — Markdown rendering, live thinking stream |
| GitHub | Trees API + `raw.githubusercontent.com` |
