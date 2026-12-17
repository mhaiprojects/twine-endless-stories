# Tweego & Story Formats

## Compiler

- **Tweego** v2.1.1 (linux x64) — https://www.motoslave.net/tweego/
- Binary: `tools/tweego`
- Story formats: `tools/storyformats/` (shipped with Tweego zip)

## Default format

- **SugarCube 2** (`sugarcube-2`) — version **2.30.0** in bundled `format.js`
- Tweego discovers formats adjacent to the `tweego` executable.

## Compile one game

```bash
cd /home/systemadmin/_WS/DevWS2/twine-endless-stories
tools/tweego -f sugarcube-2 -o build/games/example.html build/games/example.twee
```

## Python CLI

```bash
python3 build/twine_endless_cli.py validate
python3 build/twine_endless_cli.py catalog
python3 build/twine_endless_cli.py generate --count 1 --seed 1
```

## Import into Twine 2

Open https://twinery.org/ → **Import From File** → choose any generated `.html`. The embedded `<tw-storydata>` block contains passages and metadata (IFID, format, start node).