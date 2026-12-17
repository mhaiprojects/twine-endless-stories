# Twine Endless Stories

Endless interactive story generator for **Twine 2** (Twee 3 + Tweego + SugarCube 2).

## Quick start

```bash
cd twine-endless-stories
python3 build/twine_endless_cli.py generate --count 20 --seed 20251218
python3 build/twine_endless_cli.py validate
pytest tests/ -q
```

Open **`build/games/index.html`** in a browser for the catalog, or play any `build/games/*.html` directly.

## Layout

- `specs/` — product specification
- `plans/` — implementation plan
- `references/` — Tweego / Twine usage
- `prompts/` — optional Ollama templates (`--llm`)
- `build/config/` — `config.json`, `genres.json`
- `build/src/twine_endless/` — generator engine
- `build/games/` — generated `.twee`, `.html`, `index.html`
- `tools/` — Tweego binary and story formats
- `tests/` — pytest suite

## Features

- Modular OOP pipeline: config → world → graph → Twee → Tweego HTML
- Per-genre vocabulary, factions, items, CSS themes
- Main arc with stat checks and three endings; **Endless Horizon** in-story loop
- CLI endless minting: `generate --endless --max-games 5 --interval 10`

## Optional LLM

`--llm` uses Ollama at the endpoint in `build/config/config.json` (disabled by default).

## License notes

Tweego and SugarCube are by Thomas Michael Edwards (BSD). See `tools/LICENSE` and format licenses under `tools/storyformats/`.