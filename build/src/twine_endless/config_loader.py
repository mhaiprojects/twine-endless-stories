"""Load and validate external configuration."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


@dataclass
class AppConfig:
    """Root application configuration."""

    story_format: str
    format_display_name: str
    tweego_path: str
    storyformats_dir: str
    default_output_dir: str
    min_passages: int
    target_passages: int
    max_passage_depth: int
    stats: list[str]
    initial_stat_values: dict[str, int]
    ollama: dict[str, Any]
    endless_cli: dict[str, Any]
    catalog: dict[str, Any]
    genres: list[dict[str, Any]] = field(default_factory=list)
    project_root: Path = field(default_factory=Path.cwd)

    def resolve_path(self, relative: str) -> Path:
        path = Path(relative)
        if path.is_absolute():
            return path
        return (self.project_root / path).resolve()

    @property
    def tweego_binary(self) -> Path:
        return self.resolve_path(self.tweego_path)

    @property
    def storyformats_path(self) -> Path:
        return self.resolve_path(self.storyformats_dir)


class ConfigLoader:
    """Loads config.json and genres.json from a config directory."""

    def __init__(self, project_root: Path | None = None) -> None:
        self.project_root = (project_root or Path.cwd()).resolve()

    def load(self, config_dir: str | Path | None = None) -> AppConfig:
        cfg_dir = Path(config_dir) if config_dir else self.project_root / "build" / "config"
        if not cfg_dir.is_absolute():
            cfg_dir = (self.project_root / cfg_dir).resolve()

        with open(cfg_dir / "config.json", encoding="utf-8") as f:
            raw = json.load(f)
        with open(cfg_dir / "genres.json", encoding="utf-8") as f:
            genres_raw = json.load(f)

        genres = genres_raw.get("genres", [])
        if not genres:
            raise ValueError("genres.json must contain at least one genre")

        return AppConfig(
            project_root=self.project_root,
            genres=genres,
            **{k: v for k, v in raw.items() if k != "genres"},
        )

    def genre_by_id(self, config: AppConfig, genre_id: str) -> dict[str, Any]:
        for g in config.genres:
            if g["id"] == genre_id:
                return g
        raise KeyError(f"Unknown genre id: {genre_id}")

    def genre_by_name(self, config: AppConfig, name: str) -> dict[str, Any]:
        for g in config.genres:
            if g["name"] == name:
                return g
        raise KeyError(f"Unknown genre name: {name}")