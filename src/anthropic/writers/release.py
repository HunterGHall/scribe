import subprocess
import sys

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


def ask_claude(commits, style, extra):
    prompt = f"{PROMPT}\n{STYLES[style]}"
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


def main(args):
    sys.stdout.reconfigure(encoding="utf-8")

    # An optional style name comes first. The rest is extra instructions.
    style = "user"
    if args and args[0] in STYLES:
        style = args.pop(0)
    extra = " ".join(args)

    commits = get_commits()
    if not commits:
        sys.exit("No new commits since the last tag.")
    print(ask_claude(commits, style, extra))


if __name__ == "__main__":
    main(sys.argv[1:])
