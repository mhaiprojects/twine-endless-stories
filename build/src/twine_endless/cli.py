"""Command-line interface."""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

from twine_endless.catalog_builder import CatalogBuilder
from twine_endless.config_loader import ConfigLoader
from twine_endless.engine import GameGenerator
from twine_endless.validator import StoryValidator


def _project_root() -> Path:
    # build/src/twine_endless/cli.py -> project root is parents[3]
    return Path(__file__).resolve().parents[3]


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="twine-endless",
        description="Generate endless interactive Twine 2 stories (Twee 3 + Tweego).",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    gen = sub.add_parser("generate", help="Generate Twine games")
    gen.add_argument("--count", type=int, default=1, help="Number of games to generate")
    gen.add_argument("--seed", type=int, default=None, help="Base random seed")
    gen.add_argument("--output-dir", type=str, default=None, help="Output directory")
    gen.add_argument(
        "--genres",
        nargs="*",
        default=None,
        help="Genre ids or names (default: first N from config)",
    )
    gen.add_argument("--llm", action="store_true", help="Optional Ollama enhancement")
    gen.add_argument("--endless", action="store_true", help="Continuous generation mode")
    gen.add_argument(
        "--max-games",
        type=int,
        default=None,
        help="Stop after N games in --endless mode",
    )
    gen.add_argument(
        "--interval",
        type=float,
        default=None,
        help="Seconds between games in --endless mode",
    )

    cat = sub.add_parser("catalog", help="Build games catalog index.html")
    cat.add_argument("--games-dir", type=str, default=None)

    pages = sub.add_parser(
        "pages",
        help="Export docs/ for GitHub Pages from build/games HTML",
    )
    pages.add_argument("--games-dir", type=str, default=None)
    pages.add_argument("--docs-dir", type=str, default=None)

    val = sub.add_parser("validate", help="Validate twee and HTML games")
    val.add_argument("--games-dir", type=str, default=None)

    return parser


def cmd_generate(args: argparse.Namespace) -> int:
    root = _project_root()
    loader = ConfigLoader(root)
    config = loader.load()
    out = Path(args.output_dir) if args.output_dir else config.resolve_path(config.default_output_dir)
    generator = GameGenerator(config)

    genres = config.genres
    if args.genres:
        selected = []
        for gname in args.genres:
            try:
                selected.append(loader.genre_by_id(config, gname))
            except KeyError:
                selected.append(loader.genre_by_name(config, gname))
        genres = selected

    base_seed = args.seed if args.seed is not None else int(time.time()) % 1_000_000

    if args.endless:
        interval = args.interval
        if interval is None:
            interval = float(config.endless_cli.get("default_interval_seconds", 30))
        max_games = args.max_games
        if max_games is None:
            max_games = config.endless_cli.get("default_max_games")
        count = 0
        idx = 1
        while True:
            if max_games is not None and count >= max_games:
                break
            genre = genres[(idx - 1) % len(genres)]
            seed = base_seed + idx * 7919
            meta = generator.generate_one(
                genre, seed=seed, game_index=idx, output_dir=out, use_llm=args.llm
            )
            print(f"Generated: {meta['title']} -> {meta['html'].name}")
            count += 1
            idx += 1
            if max_games is not None and count >= max_games:
                break
            time.sleep(interval)
        return 0

    count = args.count
    for i in range(count):
        genre = genres[i % len(genres)]
        seed = base_seed + i * 104729
        meta = generator.generate_one(
            genre, seed=seed, game_index=i + 1, output_dir=out, use_llm=args.llm
        )
        print(f"Generated: {meta['title']} ({meta['genre']}) -> {meta['html'].name}")

    catalog = CatalogBuilder(config.catalog.get("title", "Games Catalog"))
    catalog.build(out)
    print(f"Catalog updated: {out / 'index.html'}")
    return 0


def cmd_catalog(args: argparse.Namespace) -> int:
    root = _project_root()
    config = ConfigLoader(root).load()
    games_dir = Path(args.games_dir) if args.games_dir else config.resolve_path(config.default_output_dir)
    path = CatalogBuilder(config.catalog.get("title", "Games Catalog")).build(games_dir)
    print(f"Wrote {path}")
    return 0


def cmd_pages(args: argparse.Namespace) -> int:
    root = _project_root()
    config = ConfigLoader(root).load()
    games_dir = Path(args.games_dir) if args.games_dir else config.resolve_path(config.default_output_dir)
    docs_dir = Path(args.docs_dir) if args.docs_dir else root / "docs"
    title = config.catalog.get("title", "Games Catalog")
    path = CatalogBuilder(title).export_github_pages(games_dir, docs_dir)
    print(f"GitHub Pages export: {path}")
    return 0


def cmd_validate(args: argparse.Namespace) -> int:
    root = _project_root()
    config = ConfigLoader(root).load()
    games_dir = Path(args.games_dir) if args.games_dir else config.resolve_path(config.default_output_dir)
    report = StoryValidator().validate_games_dir(games_dir)
    for issue in report.issues:
        print(f"[{issue.severity}] {issue.game}: {issue.message}")
    if report.ok:
        print("Validation passed.")
        return 0
    print("Validation failed.")
    return 1


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.command == "generate":
        return cmd_generate(args)
    if args.command == "catalog":
        return cmd_catalog(args)
    if args.command == "pages":
        return cmd_pages(args)
    if args.command == "validate":
        return cmd_validate(args)
    parser.print_help()
    return 2


if __name__ == "__main__":
    sys.exit(main())