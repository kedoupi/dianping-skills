# HOME Engine V4

The motivating development case was a quiet morning-at-home diary: an earlier run reused a nighttime lighting reference when the weather query had been skipped. The correction retrieved a matching morning weather sample and generated a fresh sheer-curtain daylight scene before generating the portrait. No private image or personal location is distributed.

The HOME lighting adapter imports shared solar and weather calculations from the sibling [Environment Engine](environment-engine.md) inside the unified `dianping-assistant` skill. The HOME-specific task ledger and cache behavior are unchanged.

## Runtime contract

This strict two-stage contract applies only to fixed-home runs where both `scripts/` are executable and private `HOME_ASSET_DIR` assets (`profile.json`, room photos, `layout.png`) are present and forwardable into the image workflow. When scripts are not mounted, or when room photos / `profile.json` / `layout.png` are absent or unforwardable in the host session, follow Path B (generic creative home fallback) in [the home diary spec](../skills/dianping-assistant/references/home-diary.md): generate one labeled creative illustration directly without a separate fixed-home environment plate, keeping visual checks, bounded retries, and accurate per-cause disclosures—report only the actual gap (unmounted two-stage script gate when assets exist, missing `profile.json`/`layout.png` when room photos exist, or missing fixed-home room originals only when room photos are actually absent/unforwardable; never claim missing room originals when only scripts or `profile.json`/`layout.png` are missing).

1. Run the lighting calculator online and save context JSON; retry once, then try host weather. Explicitly mark unavailable or unverified weather as degraded.
2. Prepare the task with the profile, room and layout reference hashes.
3. Generate the environment using the programmatically built context prompt; exact context and image hashes are required for cache reuse.
4. Inspect the environment and record all visual checks. Only a passed environment enables portrait prompt generation; the approved image hash is checked again.
5. Generate and inspect the portrait; record all checks. The ledger allows two fixes after the initial failed review.

See the [runtime commands](../skills/dianping-assistant/references/home-diary.md). The workflow is host-assisted: scripts enforce recorded states and hashes, not image perception or host tool execution. Visual verdicts must be based on actual inspection; generated images are not photographic evidence. The strict cache is deliberately conservative (even a new timestamp invalidates reuse). Tests use synthetic weather and dummy file bytes, not actual image rendering.

## Verification

Run `python3 -m unittest discover -s tests -v`. Regression tests cover weather degradation, time/weather/curtain cache mismatches, day/night collisions, stage order, complete review records and retry limits. Actual host visual quality must still be evaluated per image.

The room photo also anchors the exterior seen through each window. Attach it for environment, portrait, additions and revisions. Review window_view in both stages, including shots with no exterior visible. Re-prepare older ledgers before reusing a scene.
