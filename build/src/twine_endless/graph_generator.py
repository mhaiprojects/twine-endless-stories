"""Narrative passage graph generation."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from twine_endless.world_builder import GameWorld


@dataclass
class Passage:
    name: str
    tags: list[str] = field(default_factory=list)
    links: list[tuple[str, str]] = field(default_factory=list)  # (label, target)
    kind: str = "story"
    meta: dict[str, Any] = field(default_factory=dict)


@dataclass
class StoryGraph:
    passages: dict[str, Passage]
    start: str = "Start"

    def passage_names(self) -> list[str]:
        return [n for n in self.passages if not n.startswith("::")]

    def story_passage_count(self) -> int:
        skip = {"StoryInit", "StoryCaption"}
        return len([p for p in self.passages if p not in skip])


class GraphGenerator:
    """Builds a connected branching graph with endings and endless loop."""

    def generate(self, world: GameWorld) -> StoryGraph:
        g = world.genre
        verb = g["verbs"][0] if g["verbs"] else "act"

        passages: dict[str, Passage] = {}

        passages["StoryInit"] = Passage("StoryInit", tags=["init"], kind="init")
        passages["StoryCaption"] = Passage("StoryCaption", kind="caption")
        passages["Start"] = Passage(
            "Start",
            links=[("Step into the story", "Awakening")],
            kind="start",
        )
        passages["Awakening"] = Passage(
            "Awakening",
            links=[
                (f"{verb.capitalize()} boldly", "PathBold"),
                ("Observe and plan", "PathCautious"),
                ("Seek allies first", "PathSocial"),
            ],
        )
        passages["PathBold"] = Passage(
            "PathBold",
            links=[
                ("Press the advantage", "TrialResolve"),
                ("Grab what you can", "MidLoot"),
            ],
        )
        passages["PathCautious"] = Passage(
            "PathCautious",
            links=[
                ("Study the patterns", "TrialInsight"),
                ("Set a careful trap", "MidTrap"),
            ],
        )
        passages["PathSocial"] = Passage(
            "PathSocial",
            links=[
                ("Parley with " + world.faction_focus.split()[0], "MidParley"),
                ("Leak a rumor to " + world.rival_faction.split()[0], "MidRumor"),
            ],
        )
        passages["TrialResolve"] = Passage(
            "TrialResolve",
            links=[("Push through", "ConsequenceResolve"), ("Fall back", "MidRecovery")],
            meta={"stat": "Resolve", "threshold": 3},
        )
        passages["TrialInsight"] = Passage(
            "TrialInsight",
            links=[("Voice the truth", "ConsequenceInsight"), ("Stay silent", "MidRecovery")],
            meta={"stat": "Insight", "threshold": 2},
        )
        passages["ConsequenceResolve"] = Passage(
            "ConsequenceResolve",
            links=[("Continue toward the heart", "RisingStakes")],
        )
        passages["ConsequenceInsight"] = Passage(
            "ConsequenceInsight",
            links=[("Follow the clue", "RisingStakes")],
        )
        passages["MidLoot"] = Passage("MidLoot", links=[("Move on", "RisingStakes")])
        passages["MidTrap"] = Passage("MidTrap", links=[("Spring it", "RisingStakes")])
        passages["MidParley"] = Passage("MidParley", links=[("Seal the deal", "RisingStakes")])
        passages["MidRumor"] = Passage("MidRumor", links=[("Watch fallout", "RisingStakes")])
        passages["MidRecovery"] = Passage("MidRecovery", links=[("Regroup", "RisingStakes")])
        passages["RisingStakes"] = Passage(
            "RisingStakes",
            links=[
                ("Confront the rival faction", "ClashRivals"),
                ("Appeal to your faction", "AppealFaction"),
            ],
        )
        passages["ClashRivals"] = Passage(
            "ClashRivals",
            links=[("Fight on", "ClimaxGate"), ("Offer terms", "ClimaxGate")],
        )
        passages["AppealFaction"] = Passage(
            "AppealFaction",
            links=[("Accept their plan", "ClimaxGate"), ("Forge your own", "ClimaxGate")],
        )
        passages["ClimaxGate"] = Passage(
            "ClimaxGate",
            links=[
                ("Bet everything on courage", "FinalGamble"),
                ("Trade reputation for safety", "FinalTrade"),
            ],
        )
        passages["FinalGamble"] = Passage(
            "FinalGamble",
            links=[
                ("Face the outcome", "EndingTriumph"),
                ("Face the outcome", "EndingBittersweet"),
                ("Face the outcome", "EndingFall"),
            ],
            meta={"ending_router": True},
        )
        passages["FinalTrade"] = Passage(
            "FinalTrade",
            links=[
                ("Accept the verdict", "EndingTriumph"),
                ("Accept the verdict", "EndingBittersweet"),
                ("Accept the verdict", "EndingFall"),
            ],
            meta={"ending_router": True},
        )
        for end_name, end_key in [
            ("EndingTriumph", "good"),
            ("EndingBittersweet", "bittersweet"),
            ("EndingFall", "bad"),
        ]:
            passages[end_name] = Passage(
                end_name,
                links=[
                    ("Enter Endless Horizon mode", "EnterEndless"),
                    ("Rest — close this chapter", "Start"),
                ],
                meta={"ending": end_key},
            )
        passages["EnterEndless"] = Passage(
            "EnterEndless",
            links=[("Begin the endless chapter", "EndlessEncounter")],
        )
        passages["EndlessEncounter"] = Passage(
            "EndlessEncounter",
            kind="endless",
            links=[("Continue the horizon", "EndlessAftermath")],
        )
        passages["EndlessAftermath"] = Passage(
            "EndlessAftermath",
            kind="endless",
            links=[
                ("Another encounter awaits", "EndlessEncounter"),
                ("Pause — return to title arc", "Start"),
            ],
        )

        return StoryGraph(passages=passages)