# Changelog

## CI 门禁加固、打包凭据值校验与文档纠偏

- `.github/workflows/ci.yml` 新增覆盖 `push` 与 `pull_request` 的 `secret-scan`（官方 `gitleaks v8.30.1` SHA-256 校验后扫描历史与工作区）与 `diff-check`（全树及 PR 区间冲突标记与空白符检查）；`.gitignore` 补加 `project_sources/`。
- `scripts/package.py` 在 `_check_json_no_credentials` 增加常见凭据值模式拦截（不回显敏感值）；`scripts/sync_manifest.py` 新增只读 `--verify <installed_dir>` 逐字节 SHA-256 校验（自动排除私人 `assets/`、缓存与特定宿主插件清单，不输出私有路径或未知文件名）。
- `tests/` 扩展全仓 `git ls-files` 私人文件与图片登记门禁、扩展链接/`CLAUDE.md`/frontmatter/`README` 同步与 AST CLI/JSON 一致性校验，并将网页指令测试重构为结构、语义锚点与字节预算断言。
- 修复 `docs/skills/dianping-assistant.md` 光照策略与现行视觉/环境规范的冲突，并在 `docs/maintenance.md`、`docs/environment-engine.md`、`docs/skills/README.md` 与 `docs/architecture.md` 标注 2026-11-30 历史快照、兼容文件名与校验用法（未改动 `skills/`）。

## 单一自包含 Skill 合并与全平台打包

- 将原四个耦合 Skill 收拢为单一自包含的 `skills/dianping-assistant/`（1 个 `SKILL.md` + 8 个单一职责模块 + 同目录 8 个脚本），消除跨目录复制与断链；保留 HOME V4 冻结行为。
- 隔离 `tests/test_amap_poi.py` 工作目录与字节码环境变量；`scripts/install.py` 增加不破坏旧目录的迁移提示；新增 `scripts/package.py` 一键生成 `dist/dianping-assistant.zip`、可选 `--private-overlay` 本地私人包及 `dist/dianping-assistant-web-instructions.md`（适配 ChatGPT / Claude / Grok 网页端），并增加打包与文档链接自动测试。
- 2026-12-04 按各宿主真实格式完成实测并同步 `docs/compatibility.md` 与安装指南：ChatGPT `/skills` 传 `.zip`、Claude `Plugins` 传 `.zip`、Grok `Projects` 配单文件指令 + `.zip`、Codex / Claude Code 测隔离安装（未在实时 CLI 对话重测）。
- 2026-12-04 新增**实际可执行脚本优先、无挂载时原生直出**的双轨执行：按当前会话是否真实挂载并可执行对应 `scripts/` 分流，在未挂载脚本的网页端跳过脚本门禁直出图文并保留等价目视验收与有限次修复恢复，同时分离固定住宅分层流程与缺住宅原图时的通用居家创意配图、将 `scripts/local_repair.py` 与 `scripts/watermark_gate.py` 门禁解耦、明确 `F` 级仅阻断真实门店合成不阻断网页创意配图；补充项目来源哈希文件识别与 `/text` 边界，加固 `scripts/package.py` 的 `EXPECTED_SCRIPTS` 清单校验，并在 ChatGPT 项目（`6.2 Sol 高`）实测通过 `/test` 探店点评与 `/test /diary` 居家日记图文交付（Claude / Grok 于双轨改版前完成基础导入与对话实测）。

## 自适应摄影第一阶段

- 普通探店新增机位选择及场景/情绪/空间回归测试；保留原有时间光照与真实背景约束。

门店私人自拍支持按当地目标时间重新照明并检查成片。

## Environment Engine V1
- Share solar/weather calculations across home, indoor, outdoor and studio photography; preserve source lighting for edits. Add scenario regression tests and visual review prompts.
- Complete user guides for all four skills, configuration, architecture, workflow, examples and cloud deployment verification.

## HOME Engine V4

- Added a deterministic home diary task ledger, strict cache fingerprints, weather retry and two-stage review gates.
## Unreleased (initial open-source candidate)
- Port four existing skills and V3.1 workflow; separate private assets and configuration.
- Add installer, doctor, tests and GitHub CI.
- Platform runtime validation pending.
- Establish single-source maintenance and private resource overlay for installed plugins.

## 2026-11-30
- Add explicit home diary creative mode, approximate solar position and optional Open-Meteo context, fixed-room multi-light assumptions, reference-first image workflow and acceptance checks.

- Document the home lighting research, examples, limitations and home diary workflow in both READMEs.

- Refresh bilingual README, installation/command guide, architecture and contribution documentation.
- Add anonymized owner development case and four independently generated, labeled public illustrations with provenance.

- Add standalone guides for all four Skills and real owner-input cases; showcase four authorized actual AI lighting test outputs with provenance and limitations.

- Reorganize documentation around first-time users: Chinese default homepage, English counterpart, task-based user manual, progressive setup, and separate developer documentation.

新增按主体、材质和交互关系验收的流程及图像哈希校验。

- Added shared automatic watermark inspection and authorized overlay repair workflow.
