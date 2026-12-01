# Project workflow
The four SKILL.md files and their references are the detailed implementation.

1. Route intent: explicit command overrides defaults; bare venue → review; /diary or established home-diary context → home creative diary. Add photos to an existing event without resetting theme or outfit.
2. Venue research: verify exact branch, public facts, sources, and image provenance; grades S/A/B = own venue interior/high quality/interior/exterior, C other branch and D other venue (rejected, never a substitute), F no usable scene. Report `not_found` and `unavailable` separately, then stop the dependent image; text continues.
3. Review: about 100–200 Chinese characters, shorter when there is less evidence. Each clause quotes a recorded source; `copy_check.py` checks the quotes, not the meaning. If it cannot run or finish, only tidy the punctuation and paragraphs of the user's own words, and say so. Without real experience, write a draft to confirm from the user's photos or verified venue facts; with neither, say why there is no review text. Never default to a positive review.
4. Note: 120–300 characters, title, body, interactive question, 3–6 tags, cover, actual photos, separate private character image where possible.
5. Photo/replace: actual references for identity, clothing, expression, scene; protect background and non-target people/pets; /replace preserves source light and camera, new venue portraits follow target-time lighting and the selected camera; complete visible body and hands; no random replacement if identity missing.
6. Environment: source-image edits preserve original lighting; new private venue portraits relight a real venue reference for the target local time; time-aware creative indoor/outdoor scenes use shared solar/weather calculations; studio uses specified lighting. HOME V4 adds strict cache and staged review.
7. Quality: verify factual claims and copy, visual references, source, identity, outfit, anatomy, lighting, background, cover text. PASS deliver; REPAIR local change; REGENERATE from originals; DEGRADED disclose remaining defects. Bounded retries, retain best candidate.
8. Deliver copyable text and actual requested images; distinguish AI from real photos. No automatic publication.
9. /test records actual sources, grades, IDs, reference inputs, checks, failures, actual retries, result. No simulated pass.

Text-only skips image generation. Private /review portraits and real-venue /photo images run through `image_task.py`. Missing data or a missing required script stops the image without a substitute; text continues.

## Home creative diary

1. Use only the user's supplied mood and actual experiences for the copy; no venue research is required.
2. Resolve authorized private room references, location and local time. Run the lighting script before image generation; text-only skips this step.
3. Combine model weather, approximate solar angles, window bearings, curtain/door state and configured lamps. Distinguish assumptions from model data.
4. Create or reuse a matching lighting plate, then perform creative character composition with authorized references. Check room geometry, light sources, pose and camera viewpoint.
5. Deliver the diary and separately identified AI creative imagery; do not present it as documentary photography. Check and retry according to the [home diary specification](../skills/dianping-note/references/home-diary.md).

See [research and implementation details](../docs/home-lighting-research.md).


HOME diary V4: [deterministic task workflow and regression case](../docs/home-engine-v4.md).


统一环境光照的场景选择、限制及实测结果： [Environment Engine](../docs/environment-engine.md)。
