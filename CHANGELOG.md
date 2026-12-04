# Changelog

## 单一自包含 Skill 合并与全平台打包

- 将原四个耦合 Skill 收拢为单一自包含的 `skills/dianping-assistant/`（1 个 `SKILL.md` + 8 个单一职责模块 + 同目录 8 个脚本），消除跨目录复制与断链；保留 HOME V4 冻结行为。
- 隔离 `tests/test_amap_poi.py` 工作目录与字节码环境变量；`scripts/install.py` 增加不破坏旧目录的迁移提示；新增 `scripts/package.py` 一键生成 `dist/dianping-assistant.zip`、可选 `--private-overlay` 本地私人包及 `dist/dianping-assistant-web-instructions.md`（适配 ChatGPT / Claude / Grok 网页端），并增加打包与文档链接自动测试。
- 2026-12-04 按各宿主真实格式完成实测并同步 `docs/compatibility.md` 与安装指南：ChatGPT `/skills` 传 `.zip`、Claude `Plugins` 传 `.zip`、Grok `Projects` 配单文件指令 + `.zip`、Codex / Claude Code 测隔离安装（未在实时 CLI 对话重测）。
- 2026-12-04 新增**原生直出优先双轨执行**：在未直接挂载可执行 `scripts/` 的网页宿主环境，跳过脚本门禁改用原生搜索、原生生图/编辑与目视验收交付（不因脚本或私人住宅原图缺失阻塞或报错），补充项目来源哈希文件兼容并收紧 `/text` 边界；同步加固 `scripts/package.py` 的 `EXPECTED_SCRIPTS` 清单校验与单文件网页指令提示，并在 ChatGPT 项目（`6.2 Sol 高`）实测跑通 `/test` 探店点评与 `/test /diary` 居家日记图文交付。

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
