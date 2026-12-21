import getpass
import json
from pathlib import Path

from src.anthropic.writers import commit, release

# settings.json lives in the scribe folder.
FILE = Path(__file__).resolve().parents[2] / "settings.json"

MODELS = ["claude-opus-5-5", "claude-sonnet-5-5", "claude-haiku-5-5"]

# The settings that are picked from a list.
CHOICES = {
    "commit_style": list(commit.STYLES),
    "release_style": list(release.STYLES),
    "model": MODELS,
}


def load():
    # Start with the first choice of each, and no extra instructions.
    settings = {name: options[0] for name, options in CHOICES.items()}
    settings["extra"] = ""
    settings["api_key"] = ""

    if FILE.exists():
        try:
            saved = json.loads(FILE.read_text(encoding="utf-8"))
        except ValueError:
            print("settings.json is broken, so the defaults are used.")
            return settings
        settings.update(saved)

        # Ignore a value that is not one of the choices, such as a typo.
        for name, options in CHOICES.items():
            if settings[name] not in options:
                settings[name] = options[0]

    return settings


def save(settings):
    FILE.write_text(json.dumps(settings, indent=2), encoding="utf-8")


def pick(current, options):
    for number, option in enumerate(options, start=1):
        print(f"  {number}. {option}")
    answer = input("Number (Enter to keep): ")

    if answer.isdigit() and 1 <= int(answer) <= len(options):
        return options[int(answer) - 1]
    return current


def show(settings):
    print()
    print("SCRIBE SETTINGS")
    print(f"1. Commit style        {settings['commit_style']}")
    print(f"2. Release style       {settings['release_style']}")
    print(f"3. Model               {settings['model']}")
    print(f"4. Extra instructions  {settings['extra'] or '(none)'}")
    print(f"5. API key             {'(saved)' if settings['api_key'] else '(not set)'}")
    print("q. Save and quit")


def menu():
    settings = load()
    names = {"1": "commit_style", "2": "release_style", "3": "model"}

    try:
        while True:
            show(settings)
            answer = input("> ").strip().lower()

            if answer == "q":
                break
            elif answer in names:
                name = names[answer]
                settings[name] = pick(settings[name], CHOICES[name])
            elif answer == "4":
                settings["extra"] = input("Instructions (Enter to clear): ").strip()
            elif answer == "5":
                # getpass keeps the key off the screen.
                key = getpass.getpass("Paste key, hidden (Enter to keep, - to remove): ").strip()
                if key == "-":
                    settings["api_key"] = ""
                elif key:
                    settings["api_key"] = key
    except (KeyboardInterrupt, EOFError):
        print("\nClosed without saving.")
        return

    save(settings)
    print("Saved.")
