"""Validate Twee sources and compiled HTML."""

from __future__ import annotations

import json
import re
import uuid
from dataclasses import dataclass, field
from pathlib import Path
LINK_RE = re.compile(
    r"\[\[(?:(?P<label>[^\]|]+)\|)?(?P<target>[^\]]+)\]\]"
    r"|<<link\s+[^>]*?(?:\s+\"(?P<linkmacro>[^\"]+)\")"
)
PASSAGE_HEADER_RE = re.compile(r"^::\s+([^\[\n]+)")
STORYDATA_BLOCK_RE = re.compile(
    r"::\s+StoryData\s*\n(.*?)(?=\n::|\Z)", re.DOTALL | re.MULTILINE
)


@dataclass
class ValidationIssue:
    game: str
    message: str
    severity: str = "error"


@dataclass
class ValidationReport:
    issues: list[ValidationIssue] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not any(i.severity == "error" for i in self.issues)

    def add(self, game: str, message: str, severity: str = "error") -> None:
        self.issues.append(ValidationIssue(game, message, severity))


class StoryValidator:
    """Checks Twee structure, graph integrity, and HTML tw-storydata."""

    def validate_games_dir(self, games_dir: Path) -> ValidationReport:
        report = ValidationReport()
        games_dir = games_dir.resolve()
        twee_files = sorted(games_dir.glob("*.twee"))
        if not twee_files:
            report.add("(dir)", f"No .twee files in {games_dir}")
            return report

        for twee in twee_files:
            self._validate_twee(twee, report)
            html = twee.with_suffix(".html")
            if html.is_file():
                self._validate_html(html, twee, report)
            else:
                report.add(twee.name, f"Missing compiled HTML for {twee.name}")

        return report

    def _parse_passages(self, text: str) -> dict[str, str]:
        passages: dict[str, str] = {}
        parts = re.split(r"(?=^::\s+)", text, flags=re.MULTILINE)
        for part in parts:
            if not part.strip():
                continue
            m = PASSAGE_HEADER_RE.match(part)
            if not m:
                continue
            name = m.group(1).strip()
            if name in ("StoryTitle", "StoryData", "StoryStylesheet", "StoryJavaScript"):
                continue
            passages[name] = part
        return passages

    def _extract_links(self, passage_body: str) -> list[str]:
        targets: list[str] = []
        for m in LINK_RE.finditer(passage_body):
            t = m.group("target") or m.group("linkmacro")
            if t:
                targets.append(t.strip())
        return targets

    def _validate_twee(self, twee_path: Path, report: ValidationReport) -> None:
        game = twee_path.name
        text = twee_path.read_text(encoding="utf-8")

        if ":: StoryTitle" not in text:
            report.add(game, "Missing :: StoryTitle")
        if ":: StoryStylesheet" not in text:
            report.add(game, "Missing :: StoryStylesheet")
        if ":: Start" not in text and '\n:: Start\n' not in text:
            if not re.search(r"^:: Start(\[|\s|$)", text, re.MULTILINE):
                report.add(game, "Missing Start passage")

        sd = STORYDATA_BLOCK_RE.search(text)
        if not sd:
            report.add(game, "Missing StoryData JSON block")
        else:
            try:
                data = json.loads(sd.group(1).strip())
            except json.JSONDecodeError as exc:
                report.add(game, f"Invalid StoryData JSON: {exc}")
                data = {}
            ifid = data.get("ifid", "")
            try:
                uuid.UUID(ifid)
            except (ValueError, AttributeError):
                report.add(game, f"Invalid IFID (UUID v4 expected): {ifid}")

        passages = self._parse_passages(text)
        if len(passages) < 18:
            report.add(game, f"Only {len(passages)} story passages (need 18+)")

        all_names = set(passages.keys())
        broken: list[str] = []
        adj: dict[str, set[str]] = {n: set() for n in all_names}

        for name, body in passages.items():
            for target in self._extract_links(body):
                if target not in all_names and target != "Start":
                    broken.append(f"{name} -> {target}")
                elif target in all_names:
                    adj[name].add(target)

        if broken:
            report.add(game, f"Broken links: {', '.join(broken[:5])}")

        reachable = self._bfs_reach(adj, "Start" if "Start" in all_names else next(iter(all_names)))
        unreachable = all_names - reachable - {"StoryInit", "StoryCaption"}
        if unreachable:
            report.add(game, f"Unreachable passages: {sorted(unreachable)[:8]}")

    def _bfs_reach(self, adj: dict[str, set[str]], start: str) -> set[str]:
        seen = {start}
        queue = [start]
        while queue:
            node = queue.pop(0)
            for nxt in adj.get(node, []):
                if nxt not in seen:
                    seen.add(nxt)
                    queue.append(nxt)
        return seen

    def _validate_html(self, html_path: Path, twee_path: Path, report: ValidationReport) -> None:
        game = twee_path.name
        html = html_path.read_text(encoding="utf-8", errors="ignore")
        if "<tw-storydata" not in html:
            report.add(game, "HTML missing <tw-storydata>")
            return
        if "format=" not in html and 'format="' not in html:
            report.add(game, "HTML tw-storydata missing format attribute")

        snippet = self._extract_tw_storydata(html)
        passages = re.findall(r"<tw-passagedata\b", snippet)
        if not passages:
            report.add(game, "No tw-passagedata elements in HTML")

        twee_passages = self._parse_passages(twee_path.read_text(encoding="utf-8"))
        if len(passages) < len(twee_passages):
            report.add(
                game,
                f"HTML passage count {len(passages)} vs twee story passages {len(twee_passages)}",
            )

        ifid_m = re.search(r'<tw-storydata[^>]*\sifid="([^"]+)"', html)
        if not ifid_m:
            report.add(game, "HTML tw-storydata missing ifid attribute")
        else:
            try:
                uuid.UUID(ifid_m.group(1))
            except (ValueError, AttributeError):
                report.add(game, f"HTML IFID invalid: {ifid_m.group(1)}")

        fmt_m = re.search(r'<tw-storydata[^>]*\sformat="([^"]+)"', html)
        if not fmt_m:
            report.add(game, "HTML tw-storydata missing format attribute")

        if "SugarCube" not in html and (not fmt_m or "SugarCube" not in fmt_m.group(1)):
            report.add(game, "HTML does not appear to embed SugarCube story format")

    @staticmethod
    def _extract_tw_storydata(html: str) -> str:
        start = html.find("<tw-storydata")
        end = html.find("</tw-storydata>")
        if start == -1 or end == -1:
            raise ValueError("tw-storydata not found")
        return html[start : end + len("</tw-storydata>")]