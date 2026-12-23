import subprocess
import sys
from datetime import date
from pathlib import Path
from prompt_toolkit import prompt

import anthropic

PROMPT = """Write release notes in Markdown from the git commit messages below.
Skip empty headings. Only mention what the commits say.
Reply with the release notes only."""

# The first style is the default.
STYLES = {
    "user": """Write for the people who use the software, in plain language.
Group under New, Improved and Fixed. Leave out internal work such as tests
and refactoring. No commit hashes.""",
    "developer": """Write for developers. Group under Features, Fixes, Refactoring,
Documentation and Chores. End each bullet with its commit hash in brackets.""",
}


def run_git(*args):
    return subprocess.run(
        ["git", *args],
        capture_output=True,
        encoding="utf-8",
        errors="replace",
    )


def get_commits():
    # Find the newest tag. This fails if there are no tags yet.
    tag = run_git("describe", "--tags", "--abbrev=0")

    if tag.returncode == 0:
        log = run_git("log", f"{tag.stdout.strip()}..HEAD", "--format=- %h %s%n%b")
    else:
        log = run_git("log", "--format=- %h %s%n%b")

    if log.returncode != 0:
        sys.exit(log.stderr)
    return log.stdout


def ask_claude(commits, style, extra, model, api_key):
    prompt = f"{PROMPT}\n{STYLES[style]}"
    if extra:
        prompt += f"\nExtra instructions from the user: {extra}"

    # If the model declines, let the API retry on another one.
    # Haiku does not offer this.
    options = {}
    if model != "claude-haiku-5-5":
        options = {"betas": ["server-side-fallback-2026-07-01"], "fallbacks": "default"}

    # With no saved key, the SDK looks for ANTHROPIC_API_KEY.
    client = anthropic.Anthropic(api_key=api_key)
    response = client.beta.messages.create(
        model=model,
        max_tokens=16000,
        cache_control={"type": "ephemeral"},
        system=prompt,
        messages=[{"role": "user", "content": commits}],
        **options,
    )
    if response.stop_reason != "end_turn":
        sys.exit(f"Claude stopped early: {response.stop_reason}")

    text = ""
    for block in response.content:
        if block.type == "text":
            text += block.text
    return text


def save_notes(notes):
    top = run_git("rev-parse", "--show-toplevel").stdout.strip()
    file = Path(top) / "CHANGELOG.md"

    old = file.read_text(encoding="utf-8") if file.exists() else ""
    # The newest notes go first.
    text = f"## {date.today()}\n\n{notes.strip()}\n\n{old}"
    file.write_text(text, encoding="utf-8")
    print(f"Saved to {file}")


def count_lines(text):
    return text.count("\n") + 1


def clear_lines(count):
    # Move up one line and erase it, "count" times.
    print("\033[F\033[K" * count, end="", flush=True)


def main(args, saved={}):
    sys.stdout.reconfigure(encoding="utf-8")

    # An optional style name comes first. The rest is extra instructions.
    style = saved.get("release_style", "user")
    if args and args[0] in STYLES:
        style = args.pop(0)
    extra = " ".join([saved.get("extra", ""), *args]).strip()
    model = saved.get("model", "claude-opus-5-5")
    api_key = saved.get("api_key") or None

    commits = get_commits()
    if not commits:
        sys.exit("No new commits since the last tag.")
    notes = ask_claude(commits, style, extra, model, api_key)

    while True:
        print(notes)
        option = input("\n[y] save  [e] edit   [r] retry   [n] cancel\n> ")
        shown = count_lines(notes) + 3
        match option:
            case "y" | "Y":
                save_notes(notes)
                break
            case "e" | "E":
                print("Press Esc, then Enter, when you are done.")
                try:
                    notes = prompt(default=notes, multiline=True)
                except KeyboardInterrupt:
                    pass  # Keep the old notes.
                # The hint and the editor added their own lines.
                clear_lines(shown + 1 + count_lines(notes))
            case "r" | "R":
                try:
                    notes = ask_claude(commits, style, extra, model, api_key)
                except KeyboardInterrupt:
                    pass  # Keep the old notes.
                clear_lines(shown)
            case "n" | "N":
                break
            case _:
                print("\nUnrecognized command.")
                break


if __name__ == "__main__":
    main(sys.argv[1:])
