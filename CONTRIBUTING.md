# Contributing / 贡献说明

Thank you for contributing. The project welcomes portable workflows, bug fixes, documentation, and clearly identified public demos.

## Report an issue

Open a [GitHub issue](https://github.com/kedoupi/dianping-skills/issues) with the host and version, minimal reproduction, expected/actual behavior, and redacted evidence. Never upload personal references, credentials or private datasets to a public issue. For sensitive reports see [SECURITY.md](SECURITY.md).

## Make a change

1. Fork or create a topic branch from main.
2. Inspect [architecture](docs/architecture.md), [workflow](workflows/overview.md), and the affected Skill.
3. Preserve genuine-experience handling, reference provenance, clear AI-image identification, portability and bounded recovery. Do not auto-publish.
4. Add deterministic tests when behavior changes. Document actual host/visual testing separately.
5. Update both READMEs, relevant docs/examples and CHANGELOG when public functionality changes.
6. Open a pull request explaining what changed, tests executed and limitations.

```sh
python3 -m unittest discover -s tests -v
python3 scripts/doctor.py
git diff --check
```

Public demonstration images must be authorized for redistribution and have a provenance note. Do not submit private assets as examples. CI tests code/install behavior; it cannot certify every host's image-generation behavior.

Maintainers: follow [single-source deployment](docs/maintenance.md).
