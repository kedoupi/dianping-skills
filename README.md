# Dianping Skills

Open Agent Skills for authentic local-business reviews, lifestyle notes, fixed-home creative diaries, venue research and private virtual try-on. [中文说明](README.zh-CN.md)

## Install

Tell your agent: "Install all four skills from https://github.com/kedoupi/dianping-skills, inspect the instructions and configuration, and run the doctor script. Do not install unrelated software."

Or use the standard skills CLI (Node.js and network required):

```sh
npx skills add kedoupi/dianping-skills --skill '*'
```

From a local checkout, install to an explicitly selected agent directory:

```sh
python3 scripts/install.py --agent codex
python3 scripts/doctor.py
```

Install all four for collaboration. Individual skills can be installed separately, with limited functionality when dependencies are absent.

| Skill | Purpose |
|---|---|
| dianping-assistant | Review and routing |
| venue-research | Verify business and scene sources |
| dianping-note | Notes, covers, photo editing and fixed-home creative diaries |
| virtual-tryon-assistant | Identity, wardrobe, expression and creative photography |

## New: fixed-home creative diary

Use `/diary` or a natural-language mood note to create a diary based on your own feelings without a venue lookup. Optional AI illustrations are separately identified as creative, not real photographs.

- Reusable private room references: living room, bedroom, kitchen, dining room, bathroom and wardrobe.
- Time- and location-aware lighting context using Open-Meteo weather and approximate solar position.
- Window orientation, curtain states, daylight, indirect light and configurable artificial lamps.
- Reference-first, layered image workflow with relaxed character poses and visual checks.
- Existing wardrobe and expression resources; no fabricated asset IDs.

Example: `/diary A quiet day at home; I just want some time to myself.` Add “text only” to skip images. For imagery, configure your own authorized references with `HOME_ASSET_DIR`; details in [configuration](docs/configuration.md).

The lighting script requires Python 3.9+ and uses the standard library. Try its offline mode without network access:

```sh
python3 skills/dianping-note/scripts/home_lighting.py --latitude 39.9 --longitude 116.4 --timezone Asia/Shanghai --room living --curtain sheer --offline
```

Weather is model data; room geometry and lamp states are assumptions, not measured indoor lighting. The image-generation host performs the creative workflow; the script does not render images. See the [lighting research and implementation notes (Chinese)](docs/home-lighting-research.md).

See [configuration](docs/configuration.md), [compatibility](docs/compatibility.md), [workflow](workflows/overview.md), and [contributing](CONTRIBUTING.md).

No paid API is required for text-only workflows if the host provides search. Image workflows require an image generation/editing tool supporting reference images. Authentic reviews never fabricate experiences; generated portraits are clearly separate private creative material. No automated publishing.

This repository does not distribute private photos or third-party image datasets. Bring your own authorized assets. Not affiliated with Dianping or Amap.
