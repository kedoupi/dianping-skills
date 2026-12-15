# Single source of truth

GitHub `main`, `skills/dianping-assistant/` is the only maintained code source. Maintainer pull requests and issue follow-up on authorized machines use the development and issue modules of `project-flow`, with stricter project rules in [AGENTS.md](../AGENTS.md). The personal plugin bundles the unified `dianping-assistant` skill from this repository. Personal assets and manifests remain private and separate from source.

Fetch current main and reproduce the issue in the private environment. Fix and exercise the candidate through the affected user entry points before committing the tested source. Run the full regression against the published revision. Verify the private release by comparing the complete expected inventory of `skills/dianping-assistant/` and all tracked business files. Record the commit and private version. Report passed, failed, blocked and untested cases against a predefined case list. Keep unit results separate from the user-task pass rate. If a deployment fails, keep the previous working plugin and report drift rather than pretending it is synchronized.

Use `scripts/sync_manifest.py` to generate a deterministic inventory of all portable skill code files and `python3 scripts/sync_manifest.py --verify <installed_dir>` for read-only byte-for-byte SHA-256 verification against an installed plugin (pass the installed `dianping-assistant/` directory, its parent `skills/` directory, or a plugin root containing `skills/dianping-assistant/`; automatically excludes private `assets/`, `__pycache__/`, `.DS_Store`, `*.pyc`, and host plugin manifests `.claude-plugin/`, root `plugin.json`, and root `manifest.json`, without printing private paths or unknown filenames). Use `scripts/package.py` to produce public `.zip` bundles, single-file web instructions, or local `--private-overlay` bundles (`dist/` is gitignored). No background self-update or credentials are embedded; the maintainer's authorized Agent performs deployment at each iteration.

## Documentation release checklist

Read documentation as a first-time user: what the project does → example output → installation → first task → advanced options. Keep research and implementation details in developer docs, not as the main product entry. Use one canonical page per topic rather than accumulating duplicated sections.

- Feature changes: update the canonical Chinese README.md and English README.en.md when public capabilities change; update user-facing usage, configuration, examples, workflow and CHANGELOG as applicable. Preserve README.zh-CN.md as a compatibility redirect.
- Research: record alternatives, implementation versus proposed features, limitations, sources and observed test results under docs; distinguish manual visual checks from automated tests.
- Demo images: use redistributable independent public assets, include visible AI provenance in accompanying documentation, and never copy private assets into the public repository.
- Documentation-only commits: verify remote readback and relative links; if skills/ is unchanged, no private plugin release is needed. Rule and contributor-doc changes still require review per `project-flow` (they are not "text-only exempt" when they are agent rules or CONTRIBUTING content).

## 2026-11-30 cloud deployment verification (historical split-skill snapshot)

> Historical split-skill snapshot (2026-11-30, prior to single-skill consolidation). The current unified `skills/dianping-assistant/` package contains 17 portable files (`1 SKILL.md + 8 references/*.md + 8 scripts/*.py`); verify installed copies with `python3 scripts/sync_manifest.py --verify <installed_dir>`.

- Business source revision: `2983c7c781542436b44357cbbb380ec2af6cde47`.
- Dianping Assistant 1.29.0: all 15 expected business files match the cloud-installed copies byte for byte.
- Virtual Try-on Assistant 1.11.0: all six expected business files (including shared support) match the cloud-installed copies byte for byte.
- Private assets and configuration are not compared to public source and are not distributed.
- The next documentation-only revision leaves business source unchanged. A cloud task must use the loaded current source, not an older cached release; verify on subsequent releases.
