"""Orchestrates world, graph, render, compile."""

from __future__ import annotations

import random
import uuid
from pathlib import Path

from twine_endless.config_loader import AppConfig
from twine_endless.graph_generator import GraphGenerator
from twine_endless.ollama_enhancer import OptionalOllamaEnhancer
from twine_endless.twee_renderer import TweeRenderer
from twine_endless.twine_compiler import TwineCompiler
from twine_endless.world_builder import WorldBuilder


class GameGenerator:
    """Generate one complete Twee + HTML game."""

    def __init__(self, config: AppConfig) -> None:
        self.config = config
        self.compiler = TwineCompiler(config)
        fmt_ver = self.compiler.format_version_from_bundle()
        self.renderer = TweeRenderer(
            format_display=config.format_display_name,
            format_version=fmt_ver,
        )
        self.graph_gen = GraphGenerator()

    def generate_one(
        self,
        genre: dict,
        *,
        seed: int,
        game_index: int,
        output_dir: Path,
        use_llm: bool = False,
    ) -> dict:
        rng = random.Random(seed)
        ifid = str(uuid.uuid4())
        world = WorldBuilder(rng).build(genre, seed, game_index, ifid)
        graph = self.graph_gen.generate(world)

        if use_llm and self.config.ollama.get("enabled_by_default") is not None:
            enhancer = OptionalOllamaEnhancer(
                self.config.ollama["endpoint"],
                self.config.ollama["model"],
                int(self.config.ollama.get("timeout_seconds", 120)),
            )
            for name, passage in graph.passages.items():
                if passage.kind in ("init", "caption", "endless"):
                    continue
                blurb = self.renderer._narrative_blurb(
                    world,
                    name,
                    world.setting_primary,
                    world.faction_focus,
                    world.rival_faction,
                    world.starting_item,
                )
                passage.meta["llm_blurb"] = enhancer.enhance_blurb(world, name, blurb)

        twee_text = self.renderer.render(world, graph, self.config.initial_stat_values)
        output_dir.mkdir(parents=True, exist_ok=True)
        twee_path = output_dir / f"{world.slug}.twee"
        html_path = output_dir / f"{world.slug}.html"
        twee_path.write_text(twee_text, encoding="utf-8")
        self.compiler.compile_file(twee_path, html_path)

        return {
            "title": world.title,
            "genre": genre["name"],
            "slug": world.slug,
            "ifid": ifid,
            "seed": seed,
            "passage_count": graph.story_passage_count(),
            "twee": twee_path,
            "html": html_path,
        }