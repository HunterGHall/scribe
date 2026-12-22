import ctypes
import sys
import winreg
from pathlib import Path

from src.anthropic import settings
from src.anthropic.writers import commit, release


def install():
    # Add this folder to your PATH, so "sb" works from anywhere.
    folder = str(Path(__file__).resolve().parent)
    access = winreg.KEY_READ | winreg.KEY_WRITE

    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment", 0, access) as key:
        try:
            path, kind = winreg.QueryValueEx(key, "Path")
        except FileNotFoundError:
            path, kind = "", winreg.REG_EXPAND_SZ

        if folder.lower() in path.lower().split(";"):
            print(f"{folder} is already on your PATH.")
            return

        new_path = f"{path.rstrip(';')};{folder}" if path else folder
        winreg.SetValueEx(key, "Path", 0, kind, new_path)

    # Tell Windows the PATH changed, so new terminals see it.
    ctypes.windll.user32.SendMessageTimeoutW(0xFFFF, 0x1A, 0, "Environment", 2, 5000, None)
    print(f"Added {folder} to your PATH. Open a new terminal to use sb.")


def main():
    if len(sys.argv) < 2 or sys.argv[1] not in ("commit", "release", "settings", "install"):
        sys.exit(
            "Usage: sb commit|release [style] [extra instructions]\n"
            "       sb settings\n"
            "       sb install\n"
            f"Commit styles: {', '.join(commit.STYLES)}\n"
            f"Release styles: {', '.join(release.STYLES)}"
        )

    if sys.argv[1] == "install":
        install()
    elif sys.argv[1] == "settings":
        settings.menu()
    elif sys.argv[1] == "commit":
        commit.main(sys.argv[2:], settings.load())
    else:
        release.main(sys.argv[2:], settings.load())


if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        # Ctrl+C anywhere else just stops, without a long error.
        sys.exit("\nCancelled.")
