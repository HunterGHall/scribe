# Scribe
Commit and release writer powered by Claude.

## Setup

Needs Windows, Python 3.10 or newer, and Git.

```powershell
git clone https://github.com/HunterGHall/pocket.git scribe
cd scribe
python -m pip install anthropic prompt_toolkit
.\sb.cmd install
```

Open a new terminal, then add your Claude API key:

```powershell
sb settings
```

## Usage

```powershell
# commit message for staged changes
git add -A
sb commit

# release notes since the last tag, saved to CHANGELOG.md
sb release

# pick a style and add instructions
sb commit gitmoji "mention the bug"
sb release developer "keep it short"

# defaults, model and API key
sb settings
```

| Command | Styles (first is default) |
|---|---|
| `commit` | `conventional`, `normal`, `gitmoji`, `detailed` |
| `release` | `user`, `developer` |
