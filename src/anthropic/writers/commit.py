import subprocess
import sys
import os
from prompt_toolkit import prompt

import anthropic

PROMPT = """Write a git commit message for the diff below.
Reply with the commit message only."""

# The first style is the default.
STYLES = {
    "conventional": """Use Conventional Commits, such as "feat: add login" or "fix: stop crash".
One line under 72 characters, with no period at the end. No body.""",
    "normal": """One plain sentence starting with a verb, such as "Add login form".
No prefix and no emoji. Under 72 characters. No body.""",
    "gitmoji": """Start with one fitting gitmoji (✨ feature, 🐛 bug fix, 📝 docs,
♻️ refactor, ✅ tests, 🔧 config), then a short description.
One line under 72 characters. No body.""",
    "detailed": """A Conventional Commits first line under 72 characters,
then a blank line, then 2 to 5 short bullet points on what changed and why.""",
}


def get_staged_diff():
    result = subprocess.run(
        ["git", "diff", "--staged"],
        capture_output=True,
        encoding="utf-8",
        errors="replace",
    )
    if result.returncode != 0:
        sys.exit("git diff failed. Are you inside a git repository?")
    return result.stdout


def ask_claude(diff, style, extra, model, api_key):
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
        system=prompt,
        messages=[{"role": "user", "content": diff}],
        **options,
    )
    if response.stop_reason != "end_turn":
        sys.exit(f"Claude stopped early: {response.stop_reason}")

    text = ""
    for block in response.content:
        if block.type == "text":
            text += block.text
    return text


def count_lines(text):
    return text.count("\n") + 1


def clear_lines(count):
    # Move up one line and erase it, "count" times.
    print("\033[F\033[K" * count, end="", flush=True)


def main(args, saved={}):
    sys.stdout.reconfigure(encoding="utf-8")

    # An optional style name comes first. The rest is extra instructions.
    style = saved.get("commit_style", "conventional")
    if args and args[0] in STYLES:
        style = args.pop(0)
    extra = " ".join([saved.get("extra", ""), *args]).strip()
    model = saved.get("model", "claude-opus-5-5")
    api_key = saved.get("api_key") or None

    diff = get_staged_diff()
    if not diff:
        sys.exit("Nothing staged. Run 'git add' first.")
    message = ask_claude(diff, style, extra, model, api_key)
    
    while True:
        print(message)
        option = input("\n[y] commit  [e] edit   [r] retry   [n] cancel\n> ")
        # The message, a blank line, the menu and the ">" line.
        shown = count_lines(message) + 3
        match option:
            case "y" | "Y":
                subprocess.run(["git", "commit", "-m", message])
                break
            case "e" | "E":
                try:
                    message = prompt(default=message)
                except KeyboardInterrupt:
                    pass  # Keep the old message.
                # The editor added its own lines below the menu.
                clear_lines(shown + count_lines(message))
            case "r" | "R":
                try:
                    message = ask_claude(diff, style, extra, model, api_key)
                except KeyboardInterrupt:
                    pass  # Keep the old message.
                clear_lines(shown)
            case "n" | "N":
                break
            case _:
                print("\nUnrecognized command.")
                break


if __name__ == "__main__":
    main(sys.argv[1:])
