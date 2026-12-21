import sys

from src.anthropic.writers import commit, release


def main():
    if len(sys.argv) != 2 or sys.argv[1] not in ("commit", "release"):
        sys.exit("Usage: python main.py commit|release")

    if sys.argv[1] == "commit":
        commit.main()
    else:
        release.main()


if __name__ == "__main__":
    main()
