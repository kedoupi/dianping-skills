# Single source of truth

GitHub main, skills/ is the only maintained code source. The two personal plugin packages are deployment targets, not separate forks. Personal assets and manifests remain private and separate from source.

Every improvement: fetch current main; edit affected source; run tests; commit; publish; read back GitHub files; build plugin update overlays from exactly that revision; preserve private resources and plugin metadata; update both affected packages; read back source and compare hashes. A successful GitHub update alone is not a successful deployment. Record the deployed commit and plugin versions in the maintenance report. If a deployment fails, keep the previous working plugin and report drift rather than pretending it is synchronized.

Use scripts/sync_manifest.py to generate a deterministic inventory of all code files. Compare against source read back from each installed plugin (exclude private assets and plugin manifests). No background self-update or credentials are embedded; the maintainer's authorized Agent performs deployment at each iteration.

## Documentation release checklist

Read documentation as a first-time user: what the project does → example output → installation → first task → advanced options. Keep research and implementation details in developer docs, not as the main product entry. Use one canonical page per topic rather than accumulating duplicated sections.

- Feature changes: update the canonical Chinese README.md and English README.en.md when public capabilities change; update user-facing usage, configuration, examples, workflow and CHANGELOG as applicable. Preserve README.zh-CN.md as a compatibility redirect.
- Research: record alternatives, implementation versus proposed features, limitations, sources and observed test results under docs; distinguish manual visual checks from automated tests.
- Demo images: use redistributable independent public assets, include visible AI provenance in accompanying documentation, and never copy private assets into the public repository.
- Documentation-only commits: verify remote readback and relative links; if skills/ is unchanged, no private plugin release is needed.
