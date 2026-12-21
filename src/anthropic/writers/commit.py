import subprocess
import sys

import anthropic

PROMPT = """Write a git commit message for the diff below.
The first line is a short summary under 60 characters, starting with a verb.
If the change needs explaining, add a blank line and a few short sentences.
Reply with the commit message only."""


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


def ask_claude(diff, extra):
    prompt = PROMPT
    if extra:
        prompt += f"\nExtra instructions from the user: {extra}"

    client = anthropic.Anthropic()
    response = client.beta.messages.create(
        model="claude-opus-5-5",
        max_tokens=16000,
        system=prompt,
        messages=[{"role": "user", "content": diff}],
        # If the model declines, let the API retry on another one.
        betas=["server-side-fallback-2026-07-01"],
        fallbacks="default",
    )
    if response.stop_reason != "end_turn":
        sys.exit(f"Claude stopped early: {response.stop_reason}")

    text = ""
    for block in response.content:
        if block.type == "text":
            text += block.text
    return text


def main(extra=""):
    sys.stdout.reconfigure(encoding="utf-8")
    diff = get_staged_diff()
    if not diff:
        sys.exit("Nothing staged. Run 'git add' first.")
    print(ask_claude(diff, extra))


if __name__ == "__main__":
    main(" ".join(sys.argv[1:]))
