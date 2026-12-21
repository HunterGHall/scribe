import subprocess
import sys

import anthropic

PROMPT = """Write release notes in Markdown from the git commit messages below.
Group them under headings such as Added, Changed and Fixed.
Skip empty headings. Write for the people who use the software.
Only mention what the commits say. Reply with the release notes only."""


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
        log = run_git("log", f"{tag.stdout.strip()}..HEAD", "--format=- %s%n%b")
    else:
        log = run_git("log", "--format=- %s%n%b")

    if log.returncode != 0:
        sys.exit(log.stderr)
    return log.stdout


def ask_claude(commits, extra):
    prompt = PROMPT
    if extra:
        prompt += f"\nExtra instructions from the user: {extra}"

    client = anthropic.Anthropic()
    response = client.beta.messages.create(
        model="claude-opus-5-5",
        max_tokens=16000,
        system=prompt,
        messages=[{"role": "user", "content": commits}],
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
    commits = get_commits()
    if not commits:
        sys.exit("No new commits since the last tag.")
    print(ask_claude(commits, extra))


if __name__ == "__main__":
    main(" ".join(sys.argv[1:]))
