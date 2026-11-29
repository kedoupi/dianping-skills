# Single source of truth

GitHub main, skills/ is the only maintained code source. The two personal plugin packages are deployment targets, not separate forks. Personal assets and manifests remain private and separate from source.

Every improvement: fetch current main; edit affected source; run tests; commit; publish; read back GitHub files; build plugin update overlays from exactly that revision; preserve private resources and plugin metadata; update both affected packages; read back source and compare hashes. A successful GitHub update alone is not a successful deployment. Record the deployed commit and plugin versions in the maintenance report. If a deployment fails, keep the previous working plugin and report drift rather than pretending it is synchronized.

Use scripts/sync_manifest.py to generate a deterministic inventory of all code files. Compare against source read back from each installed plugin (exclude private assets and plugin manifests). No background self-update or credentials are embedded; the maintainer's authorized Agent performs deployment at each iteration.
