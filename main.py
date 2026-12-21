import sys

from src.anthropic.writers import commit, release


def main():
    if len(sys.argv) < 2 or sys.argv[1] not in ("commit", "release"):
        sys.exit("Usage: python main.py commit|release [extra instructions]")

    extra = " ".join(sys.argv[2:])
    if sys.argv[1] == "commit":
        commit.main(extra)
    else:
        release.main(extra)


if __name__ == "__main__":
    main()
