import json
import os

import questionary

CONFIG_PATH = os.path.expanduser("~/.repomind/config.json")


def load_config():
    """Return config dict, or None if config.json doesn't exist."""
    if not os.path.exists(CONFIG_PATH):
        return None
    with open(CONFIG_PATH) as f:
        return json.load(f)


def save_config(provider: str, model: str, api_key: str, extended_thinking: bool = True):
    """Write provider/model/api_key/extended_thinking to ~/.repomind/config.json."""
    os.makedirs(os.path.dirname(CONFIG_PATH), exist_ok=True)
    with open(CONFIG_PATH, "w") as f:
        json.dump({
            "provider": provider,
            "model": model,
            "api_key": api_key,
            "extended_thinking": extended_thinking,
        }, f, indent=2)


_PROVIDERS = ["Anthropic", "OpenAI", "MiniMax", "Ollama"]

_MODELS = {
    "Anthropic": ["claude-opus-4-6", "claude-sonnet-4-6", "claude-haiku-4-5"],
    "OpenAI":    ["gpt-4o", "gpt-4o-mini", "gpt-4-turbo"],
    "MiniMax":   ["MiniMax-Text-01", "abab6.5s-chat"],
    "Ollama":    None,  # free-text entry
}


def run_setup_wizard():
    """Interactive first-time (or /setup) configuration wizard. Returns config dict."""
    print()
    print("  repomind setup")
    print()

    # 1. Choose provider
    provider = questionary.select(
        "  Provider:",
        choices=_PROVIDERS,
    ).ask()

    # 2. Choose model
    models = _MODELS[provider]
    if models is None:
        model = questionary.text("  Model name:").ask()
    else:
        model = questionary.select(
            "  Model:",
            choices=models,
        ).ask()

    # 3. API key (hidden, skipped for Ollama)
    if provider == "Ollama":
        api_key = ""
    else:
        api_key = questionary.password("  API key:").ask()

    # 4. Extended thinking (Anthropic only)
    extended_thinking = False
    if provider == "Anthropic":
        extended_thinking = questionary.confirm(
            "  Enable extended thinking?", default=True
        ).ask()

    save_config(provider.lower(), model, api_key, extended_thinking)
    print()
    print(f"  Saved. Provider: {provider}  Model: {model}  Thinking: {extended_thinking}")
    print()
    return load_config()
