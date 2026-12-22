"""MuseumMate launcher: terminal menu (default) or Streamlit web app."""

import argparse
import subprocess
import sys
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description="MuseumMate collection and visitor system")
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--web", action="store_true", help="Launch the Streamlit web interface")
    modes.add_argument("--menu", action="store_true", help="Launch the terminal menu (default)")
    args = parser.parse_args()

    if args.web:
        app = Path(__file__).resolve().parent / "streamlit_app.py"
        command = [sys.executable, "-m", "streamlit", "run", str(app),
                   "--server.address", "127.0.0.1", "--server.port", "42069",
                   "--server.headless", "true", "--browser.gatherUsageStats", "false"]
        try:
            raise SystemExit(subprocess.call(command))
        except KeyboardInterrupt:
            raise SystemExit(0)
    from cli import run
    run()


if __name__ == "__main__":
    main()
