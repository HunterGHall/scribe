import sys

from src.anthropic import settings
from src.anthropic.writers import commit, release


def main():
    if len(sys.argv) < 2 or sys.argv[1] not in ("commit", "release", "settings"):
        sys.exit(
            "Usage: sb commit|release [style] [extra instructions]\n"
            "       sb settings\n"
            f"Commit styles: {', '.join(commit.STYLES)}\n"
            f"Release styles: {', '.join(release.STYLES)}"
        )

    if sys.argv[1] == "settings":
        settings.menu()
    elif sys.argv[1] == "commit":
        commit.main(sys.argv[2:], settings.load())
    else:
        release.main(sys.argv[2:], settings.load())


if __name__ == "__main__":
    main()
