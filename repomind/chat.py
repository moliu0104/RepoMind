import os
import anthropic
import openai
from rich.console import Console
from rich.markdown import Markdown
from rich.rule import Rule
from rich.text import Text
from repomind.retrieve import retrieve


console = Console()


def _ask_claude(client, system, history):
    text = ""
    in_thinking = False
    thinking_on = os.getenv("REPOMIND_THINKING", "1") == "1"

    stream_kwargs = dict(
        model="claude-sonnet-4-6",
        max_tokens=16000 if thinking_on else 8192,
        system=system,
        messages=history[-6:],
    )
    if thinking_on:
        stream_kwargs["thinking"] = {"type": "enabled", "budget_tokens": 10000}

    with client.messages.stream(**stream_kwargs) as stream:
        for event in stream:
            if event.type == "content_block_start":
                if event.content_block.type == "thinking":
                    in_thinking = True
                    console.print(Rule(Text("◆ thinking", style="dim italic"), style="dim", align="left"))
                elif event.content_block.type == "text":
                    in_thinking = False
            elif event.type == "content_block_delta":
                if event.delta.type == "thinking_delta":
                    print(event.delta.thinking, end="", flush=True)
                elif event.delta.type == "text_delta":
                    text += event.delta.text
            elif event.type == "content_block_stop":
                if in_thinking:
                    print()
                    console.print(Rule(style="dim"))
                    console.print()

    console.print(Markdown(text))
    return text


def _ask_openai(client, system, history):
    messages = [{"role": "system", "content": system}] + history[-6:]
    response = client.chat.completions.create(
        model="gpt-4o",
        max_tokens=1024,
        messages=messages,
    )
    return response.choices[0].message.content


def _detect_provider():
    if os.getenv("ANTHROPIC_API_KEY"):
        return "claude"
    if os.getenv("OPENAI_API_KEY"):
        return "openai"
    raise RuntimeError(
        "No API key found. Set ANTHROPIC_API_KEY or OPENAI_API_KEY in .env"
    )


def chat(collection, owner, repo, provider=None):
    provider = provider or _detect_provider()

    if provider == "claude":
        client = anthropic.Anthropic()
        ask = lambda history: _ask_claude(client, system, history)
        label = "claude"
    else:
        client = openai.OpenAI()
        ask = lambda history: _ask_openai(client, system, history)
        label = "openai"

    system = f"Answer questions about {owner}/{repo}. Always cite file paths."
    history = []

    console.print()
    console.print(Rule(style="bright_black"))
    console.print(f"  [bold]{owner}[/bold][bright_black]/[/bright_black][bold]{repo}[/bold]  [dim]{label}[/dim]")
    console.print(Rule(style="bright_black"))
    console.print()

    while True:
        try:
            user_msg = console.input("[bold bright_black]>[/bold bright_black] ").strip()
        except (KeyboardInterrupt, EOFError):
            console.print()
            break

        if user_msg.lower() in {"exit", "quit", "q"}:
            break
        if not user_msg:
            continue

        if user_msg.startswith("/"):
            cmd = user_msg.lower()
            if cmd == "/clear":
                import os as _os; _os.system("clear")
            elif cmd == "/repo":
                return cmd
            else:
                console.print(f"[dim]  Use /repo to change repos, or exit to go back.[/dim]")
            continue

        console.print()

        hits = retrieve(user_msg, collection)
        context = "\n---\n".join(f"# {h['path']}\n{h['chunk']}" for h in hits)
        prompt = f"[Relevant code]\n{context}\n\n[Question]\n{user_msg}"

        history.append({"role": "user", "content": prompt})
        answer = ask(history)
        history.append({"role": "assistant", "content": answer})
        if provider != "claude":
            console.print(Markdown(answer))

        console.print()
        console.print(Rule(style="bright_black"))
        console.print()
