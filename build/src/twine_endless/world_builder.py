"""Genre-specific world and vocabulary selection."""

from __future__ import annotations

import random
from dataclasses import dataclass, field
from typing import Any


@dataclass
class GameWorld:
    """Runtime world state for one generated game."""

    seed: int
    genre: dict[str, Any]
    title: str
    slug: str
    ifid: str
    protagonist: str
    faction_focus: str
    rival_faction: str
    starting_item: str
    bonus_item: str
    setting_primary: str
    setting_secondary: str
    encounter_pool: list[str] = field(default_factory=list)
    flavor_lines: dict[str, str] = field(default_factory=dict)


class WorldBuilder:
    """Builds a distinct world snapshot from genre config and seed."""

    TITLE_PREFIXES = [
        "Echoes of",
        "Shadows over",
        "The Last",
        "Whispers in",
        "Beyond the",
        "Cipher of",
        "Ashes at",
        "Starlit",
        "Hollow",
        "Glass",
    ]

    TITLE_NOUNS = [
        "Horizon",
        "Threshold",
        "Covenant",
        "Signal",
        "Passage",
        "Crown",
        "Veil",
        "Harbor",
        "Circuit",
        "Oath",
    ]

    def __init__(self, rng: random.Random) -> None:
        self.rng = rng

    def build(self, genre: dict[str, Any], seed: int, game_index: int, ifid: str) -> GameWorld:
        roles = genre["protagonist_roles"]
        factions = genre["factions"]
        items = genre["items"]
        settings = genre["settings"]
        encounters = genre["encounter_types"]

        protagonist = self.rng.choice(roles)
        faction_focus = self.rng.choice(factions)
        rivals = [f for f in factions if f != faction_focus]
        rival_faction = self.rng.choice(rivals) if rivals else faction_focus

        prefix = self.rng.choice(self.TITLE_PREFIXES)
        noun = self.rng.choice(self.TITLE_NOUNS)
        genre_word = genre["name"].split()[-1]
        title = f"{prefix} {genre_word} {noun}"

        slug_base = genre["id"]
        slug = f"{slug_base}-{game_index:02d}"

        flavor = {
            "hook": (
                f"As a {protagonist.replace('-', ' ')}, you stand at the edge of "
                f"{self.rng.choice(settings)}, while {faction_focus} and {rival_faction} "
                f"circle for advantage."
            ),
            "stakes": (
                f"Your {self.rng.choice(items)} may be the key — or the bait — "
                f"in a struggle that will reshape {self.rng.choice(settings)}."
            ),
        }

        return GameWorld(
            seed=seed,
            genre=genre,
            title=title,
            slug=slug,
            ifid=ifid,
            protagonist=protagonist,
            faction_focus=faction_focus,
            rival_faction=rival_faction,
            starting_item=self.rng.choice(items),
            bonus_item=self.rng.choice([i for i in items if True]),
            setting_primary=self.rng.choice(settings),
            setting_secondary=self.rng.choice([s for s in settings if s != settings[0]]),
            encounter_pool=list(encounters),
            flavor_lines=flavor,
        )