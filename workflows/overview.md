# Project workflow
`skills/dianping-assistant/SKILL.md` and its eight `references/` modules are the detailed implementation.

1. Route intent: explicit command overrides defaults; bare venue → review; /diary or established home-diary context → home creative diary. Add photos to an existing event without resetting theme or outfit.
2. Venue research: verify exact branch, public facts, sources, and image provenance; grades S/A/B = own venue interior/high quality/interior/exterior, C other branch, D other venue, F unavailable. Cross-venue material only for explicitly labeled private creativity; F blocks authentic-scene synthesis, while non-text-only web runs where store photos cannot be downloaded hand off to `references/visual.md` for explicitly labeled `AI 创意示意图·非实拍` illustration.
3. Review: 100–200 Chinese characters as appropriate, real experience only; if none, a draft to confirm, never default positive review.
4. Note: 120–300 characters, title, body, interactive question, 3–6 tags, cover, actual photos, separate private character image where possible.
5. Photo/replace: actual references for identity, clothing, expression, scene; protect background and non-target people/pets; preserve light and camera; complete visible body and hands; no random replacement if identity missing.
6. Environment: source-image edits preserve original lighting; time-aware creative indoor/outdoor scenes use shared solar/weather calculations; studio uses specified lighting. HOME V4 adds strict cache and staged review when fixed-home assets and scripts are active.
7. Quality & dual-track execution: run deterministic `scripts/*.py` when mounted and executable in the session; otherwise take native-first execution (`SKILL.md` Section 2) with host search/image tools, equivalent visual checks, and bounded retries (`REPAIR`/`REGENERATE`), never failing or dropping images merely because scripts are unmounted. Verify factual claims and copy, visual references, source, identity, outfit, anatomy, lighting, background, cover text, and watermark checks (decoupling `local_repair.py` availability from the stdlib `watermark_gate.py` final hash check). PASS deliver; REPAIR local change; REGENERATE from originals; DEGRADED disclose remaining defects. Bounded retries, retain best candidate.
8. Deliver copyable text and actual requested images; distinguish AI from real photos. No automatic publication.
9. /test records actual sources, grades, IDs, reference inputs, checks, failures, actual retries, result. No simulated pass.

Text-only skips image generation. Missing optional tool means transparent partial execution, not fictitious success.

## Home creative diary

1. Use only the user's supplied mood and actual experiences for the copy; no venue research is required.
2. Resolve authorized private room references, location and local time. When scripts and fixed-home assets (room originals, `profile.json`, `layout.png`) are both active and forwardable, run `home_lighting.py` and the two-stage environment/portrait ledger (`home_workflow.py`). When scripts are unmounted or fixed-home assets are absent/unforwardable, switch cleanly to the generic creative home fallback (native weather/lighting assumptions, single labeled image, equivalent visual checks and bounded retries, explicit per-cause disclosures distinguishing unmounted scripts from missing room originals or `profile.json`); text-only skips image generation.
3. For the fixed-home two-stage path only (scripts and fixed-home assets active), combine model weather, approximate solar angles, window bearings, curtain/door state and configured lamps, distinguishing assumptions from model data; for the generic single-image fallback path, derive lighting from native weather lookup or explicit soft-daylight assumptions without fabricating room telemetry.
4. For the fixed-home two-stage path only, create or reuse a matching environment lighting plate before performing creative character composition with authorized references. For the generic fallback path, skip the separate environment plate and generate one labeled creative image directly from available references. In both paths, run equivalent visual checks (room/scene geometry, light sources, identity, outfit, pose, camera viewpoint, and AI label) with bounded retries.
5. Deliver the diary and separately identified AI creative imagery; do not present it as documentary photography. Check and retry according to the [home diary specification](../skills/dianping-assistant/references/home-diary.md).

See [research and implementation details](../docs/home-lighting-research.md).


HOME diary V4: [deterministic task workflow and regression case](../docs/home-engine-v4.md).


统一环境光照的场景选择、限制及实测结果： [Environment Engine](../docs/environment-engine.md)。
