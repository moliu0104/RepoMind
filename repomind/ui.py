from rich.console import Console
from rich.markdown import Markdown
from rich.rule import Rule
from rich.theme import Theme

_THEME = Theme({
    "markdown.h1":         "bold default",
    "markdown.h2":         "bold default",
    "markdown.h3":         "bold default",
    "markdown.code":       "bold cyan",
    "markdown.code_block": "default",
    "markdown.link":       "cyan underline",
    "repomind.prompt":     "bold cyan",
    "repomind.dim":        "dim",
    "repomind.error":      "bold red",
    "repomind.hint":       "dim",
})

console = Console(theme=_THEME, highlight=False, force_terminal=True)


def print_header(owner: str, repo: str, provider: str, model: str):
    console.print()
    console.print(Rule(style="dim"))
    console.print(
        f"  [bold]repomind v2.0[/bold]  [dim]|[/dim]  {provider}  [dim]|[/dim]  {model}",
    )
    console.print(
        f"  [dim]Type /help for commands.[/dim]"
    )
    console.print(Rule(style="dim"))
    console.print()


def print_rule():
    console.print(Rule(style="dim"))


def print_md(text: str):
    """Render a string as Markdown."""
    console.print(Markdown(text))


def print_error(msg: str):
    console.print(f"[repomind.error]  {msg}[/repomind.error]")


def print_hint(msg: str):
    console.print(f"[repomind.hint]  {msg}[/repomind.hint]")
