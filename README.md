# Dianping Skills

Open Agent Skills for authentic local-business reviews, lifestyle notes, venue research and private virtual try-on. [中文说明](README.zh-CN.md)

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
| dianping-note | Notes, covers and photo editing |
| virtual-tryon-assistant | Identity, wardrobe, expression and photography |

See [configuration](docs/configuration.md), [compatibility](docs/compatibility.md), [workflow](workflows/overview.md), and [contributing](CONTRIBUTING.md).

No paid API is required for text-only workflows if the host provides search. Image workflows require an image generation/editing tool supporting reference images. Authentic reviews never fabricate experiences; generated portraits are clearly separate private creative material. No automated publishing.

This repository does not distribute private photos or third-party image datasets. Bring your own authorized assets. Not affiliated with Dianping or Amap.
