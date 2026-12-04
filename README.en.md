# Dianping Skills

Ordinary venue portraits now select selfie or friend-camera framing based on scene, mood and space; explicit camera requests override automatic selection.

New venue selfies use the local time at the venue by default and support a specified capture time.

**Turn your genuine experiences, everyday thoughts and photos into review and lifestyle-note drafts that you can review yourself.**

An open-source, single self-contained Agent Skill (`dianping-assistant`) for supported CLI and web AI assistants. No separate hosted app or image API is included.

[中文](README.md) · [Installation](docs/getting-started.md) · [Usage](docs/usage.md) · [Examples](docs/examples.md)

## What can I do?

| Task | Example | Result |
|---|---|---|
| Review | “I had ribs; it was good overall, but noisy. Text only.” | An authentic review draft |
| Lifestyle note | “Write a note using these photos.” | Title, copy, tags, cover and selected photos |
| Venue research | “Find public facts and usable environment references for this branch.” | Verified facts and sources |
| Home diary | “I'm tired and want a quiet day at home.” | Mood-based copy and optional labeled AI artwork |
| Virtual styling | “Use my authorized portrait and outfit references.” | Outfit recommendations or creative try-on |
| Private photography | “Create an independent AI portrait from my references.” | Clearly identified creative imagery |

## Results

<img src="docs/assets/note-cover-demo.jpg" alt="Public AI cover concept" width="260"> <img src="docs/assets/tryon-demo.jpg" alt="Independent AI virtual styling concept" width="390">

Left: independent AI cover illustration. Right: virtual styling concept. Neither is documentary photography.

![Actual owner-authorized AI lighting test with three times of day](docs/assets/cases/home-daylight-comparison.jpg)

The home diary can use weather-model data, approximate solar position and fictional scene parameters. Visual output is still subject to review. [More examples](docs/examples.md).

## Get started

Ask an Agent that supports Agent Skills to install `dianping-assistant` from this repository, or run the standard installer (Node.js and network required):

```sh
npx skills add kedoupi/dianping-skills --skill dianping-assistant
```

For ChatGPT, Claude, and Grok web clients (dual-track script-first / native-fallback execution verified with generated images in a ChatGPT Project on `6.2 Sol 高` on 2026-12-04; Claude and Grok public bundle import/chat checks were verified before that revision and have not been re-run since; host model tiers, sandbox limits, and untested web `--private-overlay` vary—see compatibility guide), generate the single `.zip` bundle and single-file instructions with:

```sh
python3 scripts/package.py
```

Then ask for a text-only review based on your real experience. For images, use an Agent with reference-image generation/editing capabilities and authorized assets. Venue research requires web search. See [requirements and installation](docs/getting-started.md) and [compatibility](docs/compatibility.md).

## Documentation

- [User guide](docs/usage.md): natural language, commands and task selection.
- [Examples](docs/examples.md): owner cases and labeled illustrations.
- [Feature module guides](docs/skills/README.md).
- [Resource configuration](docs/configuration.md).
- [Developer documentation](docs/README.md): architecture, workflow, shared Environment Engine, HOME V4, maintenance and tests.
- [Contributing](CONTRIBUTING.md) and [changelog](CHANGELOG.md).

## Privacy and license

Authentic reviews never fabricate experiences. AI images are identified as creative, not real photos or proof of visits. Nothing is published automatically. Private reference assets, sensitive configuration and credentials are not distributed. See [image provenance](docs/assets/README.md).

[MIT](LICENSE). Not affiliated with Dianping or Amap.

All visual tasks share the [Environment Engine](docs/environment-engine.md), with source-image lighting priority and time-aware creative scene modes.

Multi-subject visual review covers materials, contact, support and scene changes. See [scene review](skills/dianping-assistant/references/environment.md).

Automatic watermark inspection is enabled by default; authorized overlays may be locally repaired while attribution and provenance are preserved.
