"""Automated tests for Twine Endless Stories."""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import tempfile
import uuid
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "build" / "src"
GAMES = ROOT / "build" / "games"
CLI = ROOT / "build" / "twine_endless_cli.py"

if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from twine_endless.catalog_builder import CatalogBuilder
from twine_endless.config_loader import ConfigLoader
from twine_endless.validator import StoryValidator


def run_cli(*args: str) -> subprocess.CompletedProcess:
    env = {**os.environ, "PYTHONPATH": str(SRC)}
    return subprocess.run(
        [sys.executable, str(CLI), *args],
        cwd=ROOT,
        capture_output=True,
        text=True,
        env=env,
    )


class TestCLI:
    def test_help(self):
        r = run_cli("--help")
        assert r.returncode == 0
        assert "generate" in r.stdout

    def test_generate_help(self):
        r = run_cli("generate", "--help")
        assert r.returncode == 0
        assert "--count" in r.stdout

    def test_catalog_validate_help(self):
        assert run_cli("catalog", "--help").returncode == 0
        assert run_cli("validate", "--help").returncode == 0


class TestConfig:
    def test_load_config_and_genres(self):
        cfg = ConfigLoader(ROOT).load()
        assert len(cfg.genres) == 20
        assert cfg.min_passages >= 18
        assert set(cfg.stats) >= {"Resolve", "Health", "Insight", "Reputation"}

    def test_tweego_exists(self):
        cfg = ConfigLoader(ROOT).load()
        assert cfg.tweego_binary.is_file()


class TestTweeValidity:
    @pytest.fixture(scope="class")
    def twee_files(self):
        return sorted(GAMES.glob("*.twee"))

    def test_twenty_twee_files(self, twee_files):
        assert len(twee_files) == 20

    def test_story_metadata(self, twee_files):
        titles, ifids, genres = set(), set(), set()
        for path in twee_files:
            text = path.read_text(encoding="utf-8")
            assert ":: StoryTitle" in text
            assert ":: StoryStylesheet" in text
            assert re.search(r"^:: Start(\[|\s|$)", text, re.MULTILINE)
            sd = re.search(r":: StoryData\s*\n(\{.*?\})\s*(?=\n::|\Z)", text, re.DOTALL)
            assert sd, path.name
            data = json.loads(sd.group(1))
            uuid.UUID(data["ifid"])
            ifids.add(data["ifid"].upper())
            title = re.search(r":: StoryTitle\s*\n([^\n]+)", text).group(1).strip()
            titles.add(title)
            gm = re.search(r"//\s*(.+?)\s*—\s*seed", text)
            assert gm, path.name
            genres.add(gm.group(1).strip())
        assert len(titles) == 20
        assert len(ifids) == 20
        assert len(genres) == 20


class TestGraphAndHTML:
    def test_validator_all_games(self):
        report = StoryValidator().validate_games_dir(GAMES)
        assert report.ok, [f"{i.game}: {i.message}" for i in report.issues]

    def test_html_tw_storydata(self):
        for html in sorted(p for p in GAMES.glob("*.html") if p.name != "index.html"):
            text = html.read_text(encoding="utf-8", errors="ignore")
            assert "<tw-storydata" in text
            assert "</tw-storydata>" in text
            assert "<tw-passagedata" in text
            assert 'format="SugarCube"' in text or "SugarCube" in text
            assert "<!DOCTYPE html>" in text


class TestCatalog:
    def test_index_exists_and_links(self):
        index = GAMES / "index.html"
        assert index.is_file()
        text = index.read_text(encoding="utf-8")
        assert "Play" in text
        for twee in GAMES.glob("*.twee"):
            assert twee.name in text
            assert twee.with_suffix(".html").name in text


class TestEndlessMode:
    def test_endless_max_two(self):
        with tempfile.TemporaryDirectory() as tmp:
            r = run_cli(
                "generate",
                "--endless",
                "--max-games",
                "2",
                "--seed",
                "424242",
                "--output-dir",
                tmp,
            )
            assert r.returncode == 0, r.stderr
            twee = sorted(Path(tmp).glob("*.twee"))
            assert len(twee) == 2
            assert twee[0].stem != twee[1].stem
            report = StoryValidator().validate_games_dir(Path(tmp))
            assert report.ok