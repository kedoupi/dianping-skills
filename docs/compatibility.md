# 我用的 AI 助手能不能运行？

[首页](../README.md) · [安装指南](getting-started.md)

本项目遵循 [Agent Skills 规范](https://agentskills.io/specification)。能读取 Skill 不等于能联网、下载资料或生成图片。先核对你的宿主提供哪些工具，再选择需要的工作流。

| 客户端 | 如何安装 | 已验证范围与限制 |
|---|---|---|
| Codex | `scripts/install.py --agent codex` 或 `npx skills add` | 2026-12-04 隔离项目通过 `scripts/install.py --agent codex` 安装与 17/17 文件 SHA-256 校验通过；统一单包后尚未在实时 CLI 对话中重测 |
| Claude Code | `scripts/install.py --agent claude-code` 或 `npx skills add` | 2026-12-04 隔离项目通过 `scripts/install.py --agent claude-code` 安装与 17/17 文件 SHA-256 校验通过；统一单包后尚未在实时 CLI 对话中重测 |
| ChatGPT 网页端 | 运行 `python3 scripts/package.py`，推荐在 ChatGPT 项目中附带或配置 `dist/dianping-assistant-web-instructions.md`（配合项目自备授权素材）并选用高推理档位（如 `6.2 Sol 高`）；也可在「技能（`/skills`）→ 添加 → 从电脑上传」传 `dist/dianping-assistant.zip`（上限 780 MiB；或加 `--private-overlay` 打本地私包） | **2026-12-04 双轨改版于 ChatGPT 项目（`6.2 Sol 高`）实测通过**（后续审查补强不放宽原生直出路径）：附带单文件指令完成 `/test` 门店点评（生成 1086×1448 固定人物创意图，交叉核实分店并读取项目人物与服装库）与 `/test /diary` 居家日记（生成 1122×1402 固定人物创意图，规范披露缺少固定住宅原图及未运行脚本门禁）。此前亦实测证实：ChatGPT 默认低推理档位（如 `6.2 即时`）极易触发「图像生成失败」或跳过工作流；历史 `/plugins` 私人插件在普通新对话不会自动触发，且 `/plugins` 与 `/skills` 均不会向工具链路稳定挂载执行 `scripts/*.py`（这也是此前强制脚本门禁版本在 GPT 无法出图的根因）。`/skills` 首次上传含脚本的 Skill 会触发安全提示「需要审核」，需「批准技能」后方可使用；本轮未测 `--private-overlay` `.zip` 私包实机导入 |
| Claude 网页端 | 先在 `Settings → Capabilities` 开启「Create and edit files」，再在「Plugins → Add → Upload plugin」上传 `dist/dianping-assistant.zip` | **2026-12-04 改版前公开单包实测通过（Free 账号 Sonnet 5.5 会话受沙盒网络与工具限制）**：上传后直接可用（`v1`）；`/diary` 可自动加载 Skill，而新对话中的 `/help` 或普通点评建议显式提及 `dianping-assistant` 或由插件详情页「Try in chat」发起；容器内置 Python 3.12（含 Pillow / NumPy / SciPy）并已挂载 Skill 目录，成功实跑 `scripts/home_lighting.py`，但沙盒网络无法访问 Open-Meteo 等外部接口（退回 `--offline` 降级模式），且该会话无原生图像生成/编辑工具（按规则降级仅文案并披露）。双轨改版后尚未重测 Claude 网页端（按新规则，已挂载可执行脚本时仍照常运行）；本轮未测 `--private-overlay` 私包 |
| Grok 网页端 | 推荐新建 Grok Project：在项目「说明」粘贴 `dist/dianping-assistant-web-instructions.md` 全文，并在项目「文件」上传 `dist/dianping-assistant.zip`（独立「设置 → 技能 → 新技能」仅为手填 Markdown 表单，不支持 `.zip`） | **2026-12-04 改版前公开单包与单文件指令实测全通过**（隔离测试项目，当时单文件为 27,797 字）：与 `.zip` 联合配置后，`/help`、仅文案点评与 `/diary` 均可自动触发，Python 3.10 沙盒自动解压并实跑 `scripts/home_lighting.py`（成功联网获取 Open-Meteo 天气数据并由脚本计算太阳位置），可调用原生生图并标注 `AI 创意影像·非实拍`、如实披露缺少私有住宅资产（若仅上传 `.zip` 而不配项目「说明」，需在对话中点名该文件才会读取）。双轨改版后尚未重测 Grok 网页端；新版横幅已明确「同时挂载 `.zip` 且可运行 `scripts/` 时照常运行对应脚本门禁」，避免单文件指令误跳过可执行的 `.zip` 脚本；本轮未测 `--private-overlay` 私包 |
| Cursor、Gemini CLI、OpenCode、GitHub Copilot、Pi、Kimi Code | 按标准安装器文档安装 `dianping-assistant` | 目标环境，尚未逐一实际验证 |
| 其他宿主 | 导入 `dist/dianping-assistant.zip` 或 `dist/dianping-assistant-web-instructions.md` | 尚未验证 |

## 功能需要的工具

| 功能 | 需要 |
|---|---|
| 仅文字 | 能读取并执行 Skill |
| 核实门店 | 联网搜索或授权 POI 服务 |
| 实拍编辑、创意影像、试穿 | 支持参考图的图像生成/编辑工具 |
| 创意室内、户外及夜间环境计算 | Python 3.9+、网络天气查询；地点未知时明确降级 |
| 固定住宅时间/天气 | Python 3.9+（完整脚本流程）及天气查询；不能运行脚本时按规则人工执行并披露限制 |

实际工具与模型能力由宿主提供。先尝试 [第一次对话](getting-started.md)，需要完整验收时使用 /test。公开案例图不是所有平台均能得到同样结果的保证。

开发参考：[标准安装器](https://github.com/vercel-labs/skills) · [安装器支持的 Agent](https://github.com/vercel-labs/skills/blob/main/docs/agents.md)。本地安装器支持 `--target` 指定真实 Skill 目录，打包器见 [package.py](../scripts/package.py)。
