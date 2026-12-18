"""Build HTML catalog for generated games."""

from __future__ import annotations

import html
import json
import re
import shutil
from collections.abc import Callable
from pathlib import Path

from twine_endless.validator import StoryValidator


class CatalogBuilder:
    """Scans games directory and writes index.html."""

    def __init__(self, catalog_title: str = "Games Catalog") -> None:
        self.catalog_title = catalog_title
        self.validator = StoryValidator()

    def build(self, games_dir: Path) -> Path:
        games_dir = games_dir.resolve()
        entries = []
        for twee in sorted(games_dir.glob("*.twee")):
            meta = self._read_metadata(twee)
            entries.append(meta)

        out = games_dir / "index.html"
        out.write_text(self._render_html(entries), encoding="utf-8")
        return out

    def _read_metadata(self, twee_path: Path) -> dict:
        text = twee_path.read_text(encoding="utf-8")
        title_m = re.search(r":: StoryTitle\s*\n([^\n]+)", text)
        title = title_m.group(1).strip() if title_m else twee_path.stem

        sd_m = re.search(r":: StoryData\s*\n(\{.*?\})\s*(?=\n::|\Z)", text, re.DOTALL)
        ifid = seed = genre = "—"
        if sd_m:
            try:
                data = json.loads(sd_m.group(1))
                ifid = data.get("ifid", "—")
            except json.JSONDecodeError:
                pass

        genre_m = re.search(r"//\s*(.+?)\s*—\s*seed\s*(\d+)", text)
        if genre_m:
            genre = genre_m.group(1).strip()
            seed = genre_m.group(2)

        passages = self.validator._parse_passages(text)
        passage_count = len(passages)

        html_file = twee_path.with_suffix(".html").name
        desc_m = re.search(r"Dawn breaks over[^\.]+\.", text)
        short_desc = desc_m.group(0) if desc_m else f"Interactive {genre} tale with endless horizon mode."
        if len(short_desc) > 120:
            short_desc = short_desc[:117] + "..."

        return {
            "title": title,
            "genre": genre,
            "slug": twee_path.stem,
            "passage_count": passage_count,
            "description": short_desc,
            "seed": seed,
            "ifid": ifid,
            "twee": twee_path.name,
            "html": html_file,
        }

    def export_github_pages(self, games_dir: Path, docs_dir: Path) -> Path:
        """Copy playable HTML into docs/ for GitHub Pages (reproducible from build/games)."""
        games_dir = games_dir.resolve()
        docs_dir = docs_dir.resolve()
        games_out = docs_dir / "games"
        games_out.mkdir(parents=True, exist_ok=True)

        for path in sorted(games_dir.glob("*.html")):
            if path.name == "index.html":
                continue
            shutil.copy2(path, games_out / path.name)

        (docs_dir / ".nojekyll").write_text("", encoding="utf-8")

        entries = []
        for twee in sorted(games_dir.glob("*.twee")):
            entries.append(self._read_metadata(twee))

        index_path = docs_dir / "index.html"
        index_path.write_text(
            self._render_html(
                entries,
                play_href=lambda e: f"games/{e['html']}",
                include_twee_links=False,
                show_slug=True,
            ),
            encoding="utf-8",
        )
        return index_path

    def _render_html(
        self,
        entries: list[dict],
        *,
        play_href: Callable[[dict], str] | None = None,
        include_twee_links: bool = True,
        show_slug: bool = False,
    ) -> str:
        if play_href is None:
            play_href = lambda e: e["html"]
        cards = []
        genres = sorted({e["genre"] for e in entries})
        for i, e in enumerate(entries, start=1):
            slug_line = ""
            if show_slug:
                slug_line = f'\n  <p class="slug"><code>{html.escape(e["slug"])}</code></p>'
            twee_btn = ""
            if include_twee_links:
                twee_btn = (
                    f'\n    <a class="btn src" href="{html.escape(e["twee"])}"'
                    f'>View Source (.twee)</a>'
                )
            cards.append(
                f"""
<article class="card" data-genre="{html.escape(e['genre'])}">
  <span class="num">{i:02d}</span>
  <h2>{html.escape(e['title'])}</h2>
  <span class="badge">{html.escape(e['genre'])}</span>{slug_line}
  <p class="meta">{e['passage_count']} passages · seed {html.escape(str(e['seed']))}</p>
  <p class="desc">{html.escape(e['description'])}</p>
  <p class="ifid"><small>IFID: {html.escape(e['ifid'])}</small></p>
  <div class="actions">
    <a class="btn play" href="{html.escape(play_href(e))}">Play</a>{twee_btn}
  </div>
</article>"""
            )
        genre_options = "".join(
            f'<option value="{html.escape(g)}">{html.escape(g)}</option>' for g in genres
        )
        return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(self.catalog_title)}</title>
<style>
:root {{ --bg:#0f1220; --card:#1a1f35; --accent:#7c9cff; --text:#e8ecff; }}
* {{ box-sizing: border-box; }}
body {{ margin:0; font-family: system-ui, sans-serif; background: var(--bg); color: var(--text); }}
header {{ padding: 2rem 1.5rem 1rem; text-align: center; }}
h1 {{ margin: 0 0 0.5rem; }}
.toolbar {{ display:flex; gap:1rem; justify-content:center; flex-wrap:wrap; margin:1rem 0; }}
input, select {{ padding:0.5rem 0.75rem; border-radius:8px; border:1px solid #334; background:#12162a; color:var(--text); }}
.grid {{ display:grid; grid-template-columns: repeat(auto-fill, minmax(280px, 1fr)); gap:1rem; padding:1rem 1.5rem 3rem; max-width:1200px; margin:0 auto; }}
.card {{ background:var(--card); border-radius:12px; padding:1rem 1.25rem; border:1px solid #2a3358; }}
.num {{ opacity:0.5; font-size:0.85rem; }}
.badge {{ display:inline-block; background:#2d3a66; padding:0.2rem 0.5rem; border-radius:6px; font-size:0.75rem; }}
.slug {{ font-size:0.8rem; opacity:0.9; margin:0.35rem 0 0; }}
.slug code {{ font-size:0.78rem; }}
.meta {{ font-size:0.85rem; opacity:0.85; }}
.desc {{ font-size:0.9rem; line-height:1.45; }}
.actions {{ display:flex; gap:0.5rem; margin-top:0.75rem; flex-wrap:wrap; }}
.btn {{ text-decoration:none; padding:0.4rem 0.75rem; border-radius:8px; font-size:0.85rem; }}
.play {{ background:var(--accent); color:#0f1220; font-weight:600; }}
.src {{ border:1px solid #556; color:var(--text); }}
</style>
</head>
<body>
<header>
<h1>{html.escape(self.catalog_title)}</h1>
<p>{len(entries)} playable Twine 2 games — SugarCube endless horizons</p>
<div class="toolbar">
<label>Search <input type="search" id="q" placeholder="title, genre…"></label>
<label>Genre <select id="genre"><option value="">All</option>{genre_options}</select></label>
</div>
</header>
<main class="grid" id="grid">
{"".join(cards)}
</main>
<script>
const q = document.getElementById('q');
const genre = document.getElementById('genre');
const cards = [...document.querySelectorAll('.card')];
function filter() {{
  const term = (q.value || '').toLowerCase();
  const g = genre.value;
  cards.forEach(c => {{
    const text = c.innerText.toLowerCase();
    const okG = !g || c.dataset.genre === g;
    const okT = !term || text.includes(term);
    c.style.display = okG && okT ? '' : 'none';
  }});
}}
q.addEventListener('input', filter);
genre.addEventListener('change', filter);
</script>
</body>
</html>
"""