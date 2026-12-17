#!/usr/bin/env python3
"""CLI entrypoint for Twine Endless Stories generator."""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "build" / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from twine_endless.cli import main

if __name__ == "__main__":
    raise SystemExit(main())