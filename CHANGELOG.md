# Changelog

## 图片任务流程首版

- 新增 `image_task.py`：/review 私人图和真实门店的 /photo 用任务 JSON 串联数据、光照、机位、验收、重试和交付；图片与验收绑定，中断后可继续。
- 查不到就停：区分 `not_found` 与 `unavailable`，不使用其他门店、文字描述、假设天气或手动流程代替。居家流程移除 `--degraded`，旧任务须重新 `prepare`。
- 新增 `resource_resolver.py`，已设置但无法使用的素材不再换用其他素材。
- `environment_engine.py review` 必须提供 `--context`；统一各任务的光照规则。
- 支持从任意目录用完整路径运行脚本；Python 连不上 Open-Meteo 时，真实门店人物图可由宿主从指定地址取回原始 JSON，再由程序核对。居家图和独立创意图不使用代取。/note 的 --venue-selfie 除 --offline 外必须加 --weather-state。
- 兼容性改为按宿主能力验收，不绑定特定 AI 工具。
- 新增 `copy_check.py`：普通点评的每个短句都要引用用户原话或已核实的资料，同一段原话不能反复使用；程序不判断意思或语气是否改变。不能运行程序或检查没有完成时，只整理用户原话，不改写。点评字数只作参考，没有依据就写短。
- 缺少必需资料时，必须单独写明“查不到什么”，不能只在表格里写 empty，也不能只说脚本无法运行。
- 修复 Windows 时区与 UTF-8 测试问题、局部修图覆盖已有文件，以及必留来源标识无法交付。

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
