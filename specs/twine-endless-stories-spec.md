# Twine Endless Stories — Specification

## Purpose

CLI-driven generator that mints playable **Twine 2** interactive fiction as self-contained HTML5, with:

- Authentic **Twee 3** sources and **Tweego** compilation
- **SugarCube 2** story format (stats, inventory, macros)
- A bounded main arc (18+ passages, multiple endings) plus **in-game Endless Horizon** procedural chapters
- Optional batch endless mode at the CLI (`generate --endless`)

## Outputs

| Artifact | Location |
|----------|----------|
| Twee sources | `build/games/*.twee` |
| Compiled games | `build/games/*.html` |
| Catalog | `build/games/index.html` |
| Generator | `build/src/twine_endless/` |
| Config | `build/config/*.json` |

## Generator commands

- `generate --count N [--seed S] [--output-dir DIR] [--genres ...] [--llm]`
- `generate --endless [--max-games N] [--interval SEC]`
- `catalog [--games-dir DIR]`
- `validate [--games-dir DIR]`

## Game requirements (each title)

- Distinct genre from `build/config/genres.json` (20 configured themes)
- UUID v4 IFID in `StoryData`
- Stats: Resolve, Health, Insight, Reputation; inventory list
- Genre-specific `StoryStylesheet` palette
- Reachable passage graph from `Start`; no broken `[[links]]`
- Endings route by combined stat score; **Endless Mode** loop via `EndlessEncounter` / SugarCube `Setup.endlessEncounters`

## Non-goals

- No cloud remotes, no sudo installs
- Ollama enhancement off by default (`--llm` + config endpoint)