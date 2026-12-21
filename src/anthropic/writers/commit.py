import subprocess
import sys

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


def ask_claude(diff, style, extra):
    prompt = f"{PROMPT}\n{STYLES[style]}"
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


def main(args):
    sys.stdout.reconfigure(encoding="utf-8")

    # An optional style name comes first. The rest is extra instructions.
    style = "conventional"
    if args and args[0] in STYLES:
        style = args.pop(0)
    extra = " ".join(args)

    diff = get_staged_diff()
    if not diff:
        sys.exit("Nothing staged. Run 'git add' first.")
    print(ask_claude(diff, style, extra))


if __name__ == "__main__":
    main(sys.argv[1:])
