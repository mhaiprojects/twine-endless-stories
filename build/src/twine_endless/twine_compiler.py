"""Invoke Tweego to compile Twee to Twine 2 HTML."""

from __future__ import annotations

import subprocess
from pathlib import Path

from twine_endless.config_loader import AppConfig


class TwineCompiler:
    """Wraps Tweego CLI compilation."""

    def __init__(self, config: AppConfig) -> None:
        self.config = config

    def compile_file(self, twee_path: Path, html_path: Path | None = None) -> Path:
        twee_path = twee_path.resolve()
        if html_path is None:
            html_path = twee_path.with_suffix(".html")
        else:
            html_path = html_path.resolve()

        tweego = self.config.tweego_binary
        if not tweego.is_file():
            raise FileNotFoundError(f"Tweego binary not found: {tweego}")

        cmd = [
            str(tweego),
            "-f",
            self.config.story_format,
            "-o",
            str(html_path),
            str(twee_path),
        ]
        result = subprocess.run(cmd, capture_output=True, text=True, check=False)
        if result.returncode != 0:
            raise RuntimeError(
                f"Tweego failed ({result.returncode}):\n{result.stdout}\n{result.stderr}"
            )
        return html_path

    def format_version_from_bundle(self) -> str:
        """Read SugarCube version string from bundled format.js if present."""
        fmt_js = self.config.storyformats_path / self.config.story_format / "format.js"
        if not fmt_js.is_file():
            return "2.36.1"
        text = fmt_js.read_text(encoding="utf-8", errors="ignore")[:2000]
        import re

        m = re.search(r'"version":"([^"]+)"', text)
        if m:
            return m.group(1)
        return "2.36.1"