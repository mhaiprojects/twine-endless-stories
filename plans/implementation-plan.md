# Implementation Plan

## Phase 1 — Scaffold & toolchain

1. CRAFT layout (`specs/`, `plans/`, `references/`, `prompts/`, `build/`, `tests/`)
2. Install Tweego 2.1.1 under `tools/` (bundled `sugarcube-2` story format)
3. Local git repo (`main`, no remote)

## Phase 2 — Generator engine

1. `ConfigLoader` + `genres.json` / `config.json`
2. `WorldBuilder`, `GraphGenerator`, `TweeRenderer`, `TwineCompiler`
3. `GameGenerator` orchestration + `CLI`
4. `CatalogBuilder`, `StoryValidator`, optional `OptionalOllamaEnhancer`

## Phase 3 — Content batch

1. `generate --count 20 --seed …` across all genres
2. `catalog` → `build/games/index.html`

## Phase 4 — Quality gate

1. Pytest suite under `tests/`
2. `validate` CLI on `build/games/`
3. Logical git commits with AEDT timestamps

## Verification checklist

- [x] 20 `.twee` + 20 `.html` + catalog
- [x] Tweego compiles importable `<tw-storydata>`
- [x] Tests green (`pytest tests/ -q`)