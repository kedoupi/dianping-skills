# 我用的 AI 助手能不能运行？

[首页](../README.md) · [安装指南](getting-started.md)

本项目遵循 [Agent Skills 规范](https://agentskills.io/specification)。能读取 Skill 不等于能联网、下载资料或生成图片。先核对你的宿主提供哪些工具，再选择需要的工作流。

| 客户端 | 如何安装 | 已验证范围与限制 |
|---|---|---|
| Codex | `scripts/install.py --agent codex` 或 `npx skills add` | 统一单包合并前曾做本地安装测试；合并后尚未重测真机运行 |
| Claude Code | `scripts/install.py --agent claude-code` 或 `npx skills add` | 统一单包合并前曾做本地安装测试；合并后尚未重测真机运行 |
| ChatGPT 网页端 | 运行 `python3 scripts/package.py` 上传 `dist/dianping-assistant.zip`（或局部 `--private-overlay` 私包） | **历史记录**：拆包合并前私人插件 1.32.0 曾合并四个入口并比对 22 个业务文件；**新版单包 `dianping-assistant.zip` 尚未在新对话端到端实测**（网页沙盒通常受限外网，影响高德与天气查询） |
| Claude 网页端 | 在 Customize → Skills 上传 `dist/dianping-assistant.zip`（开启 Code execution） | **待实测**（阶段 4 验证）；网页端默认无原生参考图生图/编辑工具，未外接 MCP 生图工具时视觉链路按规则降级为纯文案/门店调查 |
| Grok 网页端 | 通过 Grok Skills/Projects 上传 `dist/dianping-assistant.zip` 或导入 `dist/dianping-assistant-web-instructions.md` | **待实测**（阶段 4 验证）；若网页环境不执行本地 Python 脚本，环境计算与门禁按规则降级人工核对并披露 |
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
