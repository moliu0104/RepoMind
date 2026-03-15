import os
import sys

from dotenv import load_dotenv
load_dotenv()

os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")
os.environ.setdefault("TQDM_DISABLE", "1")

import questionary
from repomind.config import load_config, save_config, run_setup_wizard
from repomind.ui import console, print_header, print_hint, print_error
from repomind.fetch import fetch_repo
from repomind.chunk import chunk_files
from repomind.embed import embed_and_store
from repomind.chat import chat
from repomind.session import make_entry, show_repo_picker


def _parse_url(url: str):
    """Return (owner, repo) from a GitHub URL, or None if not a GitHub URL."""
    url = url.rstrip("/")
    if url.endswith(".git"):
        url = url[:-4]
    if "github.com" not in url:
        return None
    parts = url.split("/")
    if len(parts) < 2:
        return None
    return parts[-2], parts[-1]


def _run_pipeline(owner: str, repo: str):
    """Fetch → chunk → embed. Returns the ChromaDB collection."""
    with console.status(f"  Fetching [bold]{owner}/{repo}[/bold]...", spinner="dots"):
        files = fetch_repo(owner, repo)
    console.print(f"  [dim]Fetched {len(files)} files[/dim]")

    with console.status("  Chunking...", spinner="dots"):
        chunks = chunk_files(files)
    console.print(f"  [dim]Chunked into {len(chunks)} chunks[/dim]")

    with console.status("  Embedding...", spinner="dots"):
        collection = embed_and_store(chunks, owner, repo)
    console.print(f"  [dim]Embedding done[/dim]")
    console.print()

    return collection


def main():
    # Clear terminal
    os.system("clear")

    # Load or create config
    cfg = load_config()
    if cfg is None:
        cfg = run_setup_wizard()

    # Inject API key into env so existing chat.py picks it up
    provider = cfg["provider"]      # e.g. "anthropic"
    model    = cfg["model"]
    api_key  = cfg.get("api_key", "")

    if provider == "anthropic" and api_key:
        os.environ["ANTHROPIC_API_KEY"] = api_key
    elif provider == "openai" and api_key:
        os.environ["OPENAI_API_KEY"] = api_key

    os.environ["REPOMIND_THINKING"] = "1" if cfg.get("extended_thinking", True) else "0"

    # Map config provider name → chat.py's internal label
    provider_label = "claude" if provider == "anthropic" else provider

    print_header("", "", provider.capitalize(), model)

    sessions    = []
    current_idx = -1

    # --- main repo > loop ---
    try:
        while True:
            try:
                raw = console.input("[bold cyan]repo >[/bold cyan] ").strip()
            except (KeyboardInterrupt, EOFError):
                console.print()
                break

            if not raw:
                continue

            if raw.lower() in {"exit", "quit", "q"}:
                break

            if raw.startswith("/"):
                result = _handle_command(raw, cfg, sessions, current_idx)
                if isinstance(result, dict):
                    cfg = result
                    provider       = cfg["provider"]
                    model          = cfg["model"]
                    api_key        = cfg.get("api_key", "")
                    provider_label = "claude" if provider == "anthropic" else provider
                    if provider == "anthropic" and api_key:
                        os.environ["ANTHROPIC_API_KEY"] = api_key
                    elif provider == "openai" and api_key:
                        os.environ["OPENAI_API_KEY"] = api_key
                    os.environ["REPOMIND_THINKING"] = "1" if cfg.get("extended_thinking", True) else "0"
                elif isinstance(result, int):
                    current_idx = result
                    while True:
                        ret = chat(sessions[current_idx]["collection"],
                                   sessions[current_idx]["owner"],
                                   sessions[current_idx]["repo"],
                                   provider=provider_label)
                        if ret == "/repo":
                            new_idx = show_repo_picker(sessions, current_idx)
                            if new_idx is not None:
                                current_idx = new_idx
                        else:
                            break
                continue

            parsed = _parse_url(raw)
            if parsed is None:
                print_hint("Enter a GitHub URL (e.g. https://github.com/owner/repo) or /help")
                continue

            owner, repo = parsed
            try:
                collection = _run_pipeline(owner, repo)
            except Exception as e:
                print_error(f"Failed to index {owner}/{repo}: {e}")
                continue

            sessions.append(make_entry(raw, owner, repo, collection))
            current_idx = len(sessions) - 1
            while True:
                ret = chat(sessions[current_idx]["collection"],
                           sessions[current_idx]["owner"],
                           sessions[current_idx]["repo"],
                           provider=provider_label)
                if ret == "/repo":
                    new_idx = show_repo_picker(sessions, current_idx)
                    if new_idx is not None:
                        current_idx = new_idx
                else:
                    break

        console.print("  [dim]Bye.[/dim]")
        console.print()

    finally:
        _cleanup(sessions)


_HELP_TEXT = """
  [bold]repomind commands[/bold]

  [bold cyan]/help[/bold cyan]     show this message
  [bold cyan]/setup[/bold cyan]    re-run provider / model / key wizard
  [bold cyan]/config[/bold cyan]   show current provider, model, and masked key
  [bold cyan]/repo[/bold cyan]     list indexed repos and switch between them
  [bold cyan]/clear[/bold cyan]    clear the terminal

  [bold cyan]exit[/bold cyan]      quit repomind
"""


def _handle_command(cmd: str, cfg: dict, sessions: list, current_idx: int):
    """
    Dispatch slash commands.
    Returns: updated cfg dict  → if /setup ran
             int index         → if /repo picked a session
             None              → all other cases
    """
    cmd = cmd.strip().lower()

    if cmd == "/help":
        console.print(_HELP_TEXT)

    elif cmd == "/clear":
        os.system("clear")

    elif cmd == "/config":
        new_cfg = _show_config(cfg)
        if new_cfg is not None:
            return new_cfg

    elif cmd == "/setup":
        new_cfg = run_setup_wizard()
        console.print("  [dim]Config updated.[/dim]\n")
        return new_cfg

    elif cmd == "/repo":
        new_idx = show_repo_picker(sessions, current_idx)
        if new_idx is not None:
            return new_idx

    else:
        print_hint(f"Unknown command: {cmd}  (type /help)")

    return None


def _show_config(cfg: dict):
    """Show current config and offer to edit individual settings. Returns updated cfg or None."""
    key = cfg.get("api_key", "")
    masked = f"...{key[-4:]}" if len(key) >= 4 else "—"
    thinking = cfg.get("extended_thinking", True)
    is_anthropic = cfg.get("provider") == "anthropic"

    console.print(
        f"\n  [bold]provider[/bold]          {cfg['provider']}\n"
        f"  [bold]model[/bold]             {cfg['model']}\n"
        f"  [bold]key[/bold]               {masked}\n"
        + (f"  [bold]extended thinking[/bold]  {'on' if thinking else 'off'}\n" if is_anthropic else "")
    )

    _DONE = "— done —"
    choices = ["extended thinking  →  " + ("off" if thinking else "on")] if is_anthropic else []
    choices.append(_DONE)

    pick = questionary.select("  Edit setting:", choices=choices).ask()
    console.print()

    if pick is None or pick == _DONE:
        return None

    # Toggle extended thinking
    new_thinking = not thinking
    save_config(cfg["provider"], cfg["model"], cfg["api_key"], new_thinking)
    os.environ["REPOMIND_THINKING"] = "1" if new_thinking else "0"
    console.print(f"  [dim]Extended thinking {'enabled' if new_thinking else 'disabled'}.[/dim]\n")
    return load_config()


def _cleanup(sessions: list):
    """Delete all ChromaDB collection dirs for this session. Never touches config.json."""
    import shutil
    base = os.path.expanduser("~/.repomind")
    deleted = 0
    for s in sessions:
        path = os.path.join(base, f"{s['owner']}-{s['repo']}")
        if os.path.exists(path):
            shutil.rmtree(path, ignore_errors=True)
            deleted += 1
    if deleted:
        console.print(f"  [dim]{deleted} collection{'s' if deleted != 1 else ''} deleted.[/dim]")


if __name__ == "__main__":
    main()
