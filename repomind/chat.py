import os
import anthropic
import openai
from repomind.retrieve import retrieve


def _ask_claude(client, system, history):
    response = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=1024,
        system=system,
        messages=history[-6:],
    )
    return response.content[0].text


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
        label = "Claude"
    else:
        client = openai.OpenAI()
        ask = lambda history: _ask_openai(client, system, history)
        label = "OpenAI"

    system = f"Answer questions about {owner}/{repo}. Always cite file paths."
    history = []

    print(f"\n[{owner}/{repo}] Ready ({label}). Type 'exit' to quit.\n")
    while True:
        try:
            user_msg = input(f"[{owner}/{repo}] > ").strip()
        except (KeyboardInterrupt, EOFError):
            print()
            break

        if user_msg.lower() in {"exit", "quit", "q"}:
            break
        if not user_msg:
            continue

        hits = retrieve(user_msg, collection)
        context = "\n---\n".join(f"# {h['path']}\n{h['chunk']}" for h in hits)
        prompt = f"[Relevant code]\n{context}\n\n[Question]\n{user_msg}"

        history.append({"role": "user", "content": prompt})
        answer = ask(history)
        history.append({"role": "assistant", "content": answer})
        print(f"\n{answer}\n")
