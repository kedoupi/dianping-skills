# Dianping Skills · 大众点评助手

Four open-source Agent Skills for genuine local-business reviews, illustrated lifestyle notes, fixed-home creative diaries and virtual styling. Write in your own words, keep real experiences separate from AI-created imagery, and let an Agent handle the workflow.

[中文文档](README.zh-CN.md) · [Quick start](docs/getting-started.md) · [Examples](docs/examples.md) · [Architecture](docs/architecture.md)

[![CI](https://github.com/kedoupi/dianping-skills/actions/workflows/ci.yml/badge.svg)](https://github.com/kedoupi/dianping-skills/actions/workflows/ci.yml) [![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

## What can it do?

| Task | Example instruction | Output |
|---|---|---|
| Authentic review | `/review Actual experience: ribs tasted good, room was noisy; text only` | Natural review based on supplied experience |
| Illustrated note | `/note Write a quiet café note using my uploaded photos` | Title, body, tags, cover and selected real photos |
| Home diary | `/diary I feel tired and want a peaceful day at home` | Mood-based copy and optional labeled AI creative imagery |
| Private photography | `/photo Create a private creative portrait from my authorized references` | Separate creative composition |
| Virtual styling | Give the try-on skill an authorized adult portrait and outfit reference | Outfit selection and virtual try-on |
| Venue research | Give an exact venue name, address or link | Verifiable branch facts, sources and scene provenance |

## Examples at a glance

| Home lighting study | Virtual outfit concept |
|---|---|
| ![AI illustration: same fictional living room under three lighting conditions](docs/assets/cases/home-daylight-comparison.jpg) | ![AI illustration: fictional outfit and model](docs/assets/tryon-demo.jpg) |
| Morning, midday and night lighting comparison | Garment/reference concept vs. illustrated outfit |

**Left: actual owner-authorized AI development test; right: independent public AI styling illustration. Neither is documentary photography.** See [case studies, inputs and expected outputs](docs/examples.md), including the owner’s actual home-diary development case.

## Install

Tell your Agent:

> Install all four skills from https://github.com/kedoupi/dianping-skills, read the configuration guide, and run the doctor script.

Or use the standard skills CLI (Node.js and network required):

```sh
npx skills add kedoupi/dianping-skills --skill '*'
```

From a local checkout (run in your target project, invoke the script by its checkout path):

```sh
python3 /path/to/dianping-skills/scripts/install.py --agent codex
python3 /path/to/dianping-skills/scripts/doctor.py
```

For Claude Code use `--agent claude-code`; for other hosts, use an explicit `--target` accepted by the host. The installer will not overwrite existing skills. See the [installation and update guide](docs/getting-started.md) and [tested compatibility](docs/compatibility.md). A skill loader alone does not provide search or image tools.

## Four cooperating skills

| Skill | Responsibility |
|---|---|
| [dianping-assistant](skills/dianping-assistant/SKILL.md) | Intent routing, authentic review and delivery |
| [venue-research](skills/venue-research/SKILL.md) | Branch verification and public source research |
| [dianping-note](skills/dianping-note/SKILL.md) | Notes, covers, photo editing and home diaries |
| [virtual-tryon-assistant](skills/virtual-tryon-assistant/SKILL.md) | Authorized references, wardrobe, expressions and private photography |

See the [four standalone Skill guides](docs/skills/README.md) for direct invocation, inputs, outputs, and limitations. Install all four for full collaboration. The workflow uses host-provided search and image-generation/editing tools, not a bundled hosted image API.

## Fixed-home lighting

The Python 3.9+ lighting script estimates solar position and combines weather-model data, window bearings, curtains, door state and configured indoor lamps. It produces context JSON for the Agent, not a rendered photograph.

```sh
python3 skills/dianping-note/scripts/home_lighting.py --latitude 39.9 --longitude 116.4 --timezone Asia/Shanghai --room living --curtain sheer --offline
```

Provide your own authorized room references via `HOME_ASSET_DIR`. [Research and implementation](docs/home-lighting-research.md) explains data sources, limitations and visual tests. Weather data are model estimates; indoor geometry and lamp states are assumptions.

## Documentation

- [Getting started](docs/getting-started.md) — installation, updates and commands.
- [Examples](docs/examples.md) — inputs, output samples, image gallery and owner case study.
- [Configuration](docs/configuration.md) — optional resources and environment variables.
- [Architecture](docs/architecture.md) and [workflow](workflows/overview.md) — routing, data and visual quality checks.
- [Compatibility](docs/compatibility.md) — verified and untested hosts.
- [Contributing](CONTRIBUTING.md), [maintenance](docs/maintenance.md), [changelog](CHANGELOG.md).

## Development

```sh
python3 -m unittest discover -s tests -v
python3 scripts/doctor.py
```

## Privacy and license

Authentic reviews do not invent experiences. AI illustrations are labeled and kept separate from real photos; nothing is automatically published. Private portraits, private home assets, third-party datasets and credentials are not distributed. Bring authorized assets. Public examples are synthetic or owner-authorized AI test outputs; source portraits, private scene assets and configurations are excluded.

Code and documentation: [MIT](LICENSE). See [demo image provenance](docs/assets/README.md). Not affiliated with Dianping or Amap.

## HOME Engine V4

The home diary uses a task ledger, exact-context cache fingerprint, generated lighting prompts and two visual review gates. See [workflow details](docs/home-engine-v4.md).
