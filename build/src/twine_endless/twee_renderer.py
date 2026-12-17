"""Render Twee 3 source from world + graph."""

from __future__ import annotations

import json
import re
from typing import Any

from twine_endless.graph_generator import Passage, StoryGraph
from twine_endless.world_builder import GameWorld


class TweeRenderer:
    """Produces Twee 3 with SugarCube macros and genre styling."""

    def __init__(self, format_display: str = "SugarCube", format_version: str = "2.36.1") -> None:
        self.format_display = format_display
        self.format_version = format_version

    def render(self, world: GameWorld, graph: StoryGraph, config_stats: dict[str, int]) -> str:
        parts: list[str] = []
        parts.append(f":: StoryTitle\n{world.title}\n")
        story_data = {
            "ifid": world.ifid.upper(),
            "format": self.format_display,
            "format-version": self.format_version,
            "start": graph.start,
            "tag-colors": {},
            "zoom": 1,
        }
        parts.append(f":: StoryData\n{json.dumps(story_data, indent=2)}\n")
        parts.append(self._stylesheet(world))
        parts.append(self._story_javascript(world))
        for name in self._passage_order(graph):
            passage = graph.passages[name]
            parts.append(self._render_passage(world, passage, config_stats))
        return "\n".join(parts) + "\n"

    def _passage_order(self, graph: StoryGraph) -> list[str]:
        order = [
            "StoryInit",
            "StoryCaption",
            "Start",
        ]
        rest = [n for n in graph.passages if n not in order]
        return order + sorted(rest)

    def _stylesheet(self, world: GameWorld) -> str:
        p = world.genre["palette"]
        css = f""":: StoryStylesheet
body {{ background: {p['bg']}; color: {p['text']}; }}
#story-caption {{ color: {p['accent']}; border-color: {p['accent']}; }}
a {{ color: {p['accent']}; }}
a:hover {{ color: {p['danger']}; }}
.tw-stats {{ border: 1px solid {p['accent']}; padding: 0.5em; margin-bottom: 1em; }}
.passage {{ max-width: 40em; line-height: 1.6; }}
"""
        return css

    def _story_javascript(self, world: GameWorld) -> str:
        encounters = world.encounter_pool
        encounters_js = json.dumps(encounters)
        items = world.genre["items"]
        js = f""":: StoryJavaScript
window.EndlessEngine = window.EndlessEngine || {{}};
Setup.endlessEncounters = {encounters_js};
Setup.endlessItems = {json.dumps(items)};
Setup.endlessSeed = {world.seed};
"""
        return js

    def _render_passage(self, world: GameWorld, passage: Passage, config_stats: dict[str, int]) -> str:
        tag_str = f"[{','.join(passage.tags)}]" if passage.tags else ""
        header = f":: {passage.name}{tag_str}\n"
        body = self._body_for_passage(world, passage, config_stats)
        links = self._format_links(passage)
        if links:
            body = body.rstrip() + "\n\n" + links
        return header + body + "\n"

    def _body_for_passage(self, world: GameWorld, passage: Passage, config_stats: dict[str, int]) -> str:
        g = world.genre
        setting = world.setting_primary
        rival = world.rival_faction
        ally = world.faction_focus
        item = world.starting_item

        if passage.kind == "init":
            init_lines = ["<<set $chapter to 1>>", "<<set $endlessScore to 0>>"]
            for stat, val in config_stats.items():
                safe = self._var_name(stat)
                init_lines.append(f"<<set ${safe} to {val}>>")
            inv = [world.starting_item, world.bonus_item]
            init_lines.append(f"<<set $inventory to {json.dumps(inv)}>>")
            init_lines.append("<<set $endlessMode to false>>")
            return "\n".join(init_lines)

        if passage.kind == "caption":
            stats_ui = []
            for stat in config_stats:
                safe = self._var_name(stat)
                stats_ui.append(f"{stat}: @@#stat-{safe};{{{{${safe}}}}}@@")
            inv_ui = "Items: <<for _i range $inventory>>• _i <</for>>"
            return (
                '<div class="tw-stats">'
                + " | ".join(stats_ui)
                + f"<br>Chapter: {{$chapter}} | Endless: {{$endlessMode ? 'ON' : 'off'}}"
                + f"<br>{inv_ui}"
                + "</div>"
            )

        if passage.name == "Start":
            return (
                f"// {g['name']} — seed {world.seed}\n"
                f"''{world.title}''\n\n"
                f"{world.flavor_lines['hook']}"
            )

        if passage.kind == "endless" and passage.name == "EndlessEncounter":
            return self._endless_encounter_body(world)

        if passage.kind == "endless" and passage.name == "EndlessAftermath":
            return (
                "<<if $lastEndlessHealthDelta lt 0>>"
                "You stagger, counting the cost of <<print $lastEncounter>>.\n<<else>>"
                "You savor a hard-won beat after <<print $lastEncounter>>.\n<</if>>\n"
                "Loot tally: <<print $endlessScore>> | Stakes rise with chapter <<print $chapter>>."
            )

        if passage.name == "EnterEndless":
            return (
                "<<set $endlessMode to true>>\n"
                "''Endless Horizon'' opens: procedural chapters stitched from "
                f"{g['name']} folklore — {', '.join(g['verbs'][:3])} without final credits.\n"
            )

        if passage.meta.get("ending_router"):
            return (
                "<<silently>>\n"
                "<<set _score to $Resolve + $Health + $Insight + $Reputation>>\n"
                "<</silently>>\n"
                "The moment crystallizes in <<print '" + setting + "'>>.\n\n"
                "<<if _score gte 10>>[[Triumph|EndingTriumph]]\n"
                "<<elseif _score gte 6>>[[Bittersweet close|EndingBittersweet]]\n"
                "<<else>>[[Fall|EndingFall]]<</if>>"
            )

        if passage.meta.get("stat"):
            stat = passage.meta["stat"]
            safe = self._var_name(stat)
            thresh = passage.meta["threshold"]
            return (
                f"You test your **{stat}** against {rival} at {setting}.\n\n"
                f"<<if ${safe} gte {thresh}>>"
                f"Success — you {g['verbs'][0]} with confidence.\n"
                f"<<set ${safe} to ${safe} + 1>>\n<<else>>"
                f"Strain shows; you lose ground.\n"
                f"<<set $Health to $Health - 1>>\n<</if>>"
            )

        ending = passage.meta.get("ending")
        if ending == "good":
            text = g["endings_good"]
            return f"''Victory''\n\n{text}\n\n<<set $Reputation to $Reputation + 2>>"
        if ending == "bittersweet":
            text = g["endings_bittersweet"]
            return f"''Bittersweet''\n\n{text}\n\n<<set $Insight to $Insight + 1>>"
        if ending == "bad":
            text = g["endings_bad"]
            return f"''Collapse''\n\n{text}\n\n<<set $Health to 0>>"

        # Default narrative block per passage name
        custom = self._narrative_blurb(world, passage.name, setting, ally, rival, item)
        return custom

    def _narrative_blurb(
        self, world: GameWorld, name: str, setting: str, ally: str, rival: str, item: str
    ) -> str:
        g = world.genre
        verb = g["verbs"][min(len(g["verbs"]) - 1, hash(name) % len(g["verbs"]))]
        templates = {
            "Awakening": (
                f"Dawn breaks over {setting}. As {world.protagonist.replace('-', ' ')}, "
                f"you clutch the {item} while {ally} scouts whisper of {rival}."
            ),
            "PathBold": f"You choose speed over safety, ready to {verb} through the {setting}.",
            "PathCautious": f"Patience becomes weapon — every shadow in {setting} might be {rival}.",
            "PathSocial": f"Words and debts matter; {ally} watches how you treat strangers.",
            "MidLoot": f"Hidden caches reveal trade goods — you tuck one beside the {item}.",
            "MidTrap": f"A snare meant for {rival} might also catch innocents. <<set $Insight to $Insight + 1>>",
            "MidParley": f"Negotiators from {ally} demand proof you still serve the common cause.",
            "MidRumor": f"You seed gossip about {rival}; <<set $Reputation to $Reputation + 1>> if it sticks.",
            "MidRecovery": f"You bind wounds and recalibrate plans beneath {setting}'s looming architecture.",
            "RisingStakes": world.flavor_lines["stakes"],
            "ClashRivals": f"{rival} strikes at {setting}. <<set $Resolve to $Resolve + 1>> if you hold the line.",
            "AppealFaction": f"{ally} offers resources — strings attached to your future choices.",
            "ClimaxGate": f"Every path funnels here: {setting} will remember what you do next.",
        }
        base = templates.get(
            name,
            f"In {setting}, you {verb} while factions reshape the board. "
            f"The {item} hums with possibility.",
        )
        if "Mid" in name and name not in templates:
            base += f"\n\n<<if $Health lte 1>>Your wounds demand caution.<</if>>"
        return base

    def _endless_encounter_body(self, world: GameWorld) -> str:
        return (
            "<<silently>>\n"
            "<<set $chapter to $chapter + 1>>\n"
            "<<set _idx to random(0, Setup.endlessEncounters.length - 1)>>\n"
            "<<set $lastEncounter to Setup.endlessEncounters[_idx]>>\n"
            "<<set _loot to random(1, 3)>>\n"
            "<<set $endlessScore to $endlessScore + _loot>>\n"
            "<<set _risk to random(0, 2)>>\n"
            "<<if _risk eq 0>><<set $Health to $Health - 1>><<set $lastEndlessHealthDelta to -1>>\n"
            "<<else>><<set $Resolve to $Resolve + 1>><<set $lastEndlessHealthDelta to 1>><</if>>\n"
            "<<if random(0,1) eq 1>><<set $inventory to $inventory.concat("
            "[Setup.endlessItems[random(0, Setup.endlessItems.length - 1)]])>><</if>>\n"
            "<</silently>>\n"
            f"''Chapter <<print $chapter>> — Endless Horizon''\n\n"
            "Procedural tide: **<<print $lastEncounter>>** unfolds across "
            f"{world.setting_secondary}. "
            f"You {world.genre['verbs'][-1]} because stopping is not in the {world.genre['name']} charter."
        )

    def _format_links(self, passage: Passage) -> str:
        if passage.meta.get("ending_router"):
            return ""
        lines = []
        for label, target in passage.links:
            lines.append(f"[[{label}|{target}]]")
        return "\n".join(lines)

    @staticmethod
    def _var_name(stat: str) -> str:
        return re.sub(r"[^A-Za-z0-9_]", "", stat)