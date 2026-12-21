import sys

from src.anthropic.writers import commit, release


def main():
    if len(sys.argv) < 2 or sys.argv[1] not in ("commit", "release"):
        sys.exit(
            "Usage: python main.py commit|release [style] [extra instructions]\n"
            f"Commit styles: {', '.join(commit.STYLES)}\n"
            f"Release styles: {', '.join(release.STYLES)}"
        )

    if sys.argv[1] == "commit":
        commit.main(sys.argv[2:])
    else:
        release.main(sys.argv[2:])


if __name__ == "__main__":
    main()
