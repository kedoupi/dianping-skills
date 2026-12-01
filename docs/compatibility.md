# 我用的 AI 助手能不能运行？

[首页](../README.md) · [安装指南](getting-started.md)

本项目遵循 [Agent Skills 规范](https://agentskills.io/specification)。能读取 Skill 不等于能联网、下载资料或生成图片。先核对你的宿主提供哪些工具，再选择需要的工作流。

| 客户端 | 如何安装 | 已验证范围 |
|---|---|---|
| Codex | 本地安装器 .agents/skills 或标准安装器 | 本地安装测试；不保证全部运行时能力 |
| Claude Code | 本地安装器 .claude/skills 或标准安装器 | 本地安装测试；不保证全部运行时能力 |
| ChatGPT | 平台对应插件或 Skills 打包机制 | 私人插件 1.32.0 已合并四个入口，22 个业务文件已逐项与 GitHub 比对；新对话端到端生图仍待验证 |
| Cursor、Gemini CLI、OpenCode、GitHub Copilot、Pi、Kimi Code | 按标准安装器文档选择宿主 | 目标环境，尚未逐一实际验证 |
| 其他宿主 | 平台自己的导入方式 | 尚未验证 |

## 功能需要的工具

| 功能 | 需要 |
|---|---|
| 仅文字 | 能读取并执行 Skill |
| 核实门店 | 联网搜索或授权 POI 服务 |
| 实拍编辑、创意影像、试穿 | 支持参考图的图像生成/编辑工具 |
| 创意室内、户外及夜间环境计算 | Python 3.9+、使用真实地点时需要网络天气查询，查不到就停止图片任务 |
| /review 私人图、真实门店的 /photo | Python 3.9+、能读写任务文件、天气查询及支持参考图的生图工具；不能运行脚本时只提供文案 |
| 固定住宅时间/天气 | Python 3.9+ 及天气查询；不能运行脚本或查不到天气时停止图片任务，日记文字照常 |

实际工具与模型能力由宿主提供。先尝试 [第一次对话](getting-started.md)，需要完整验收时使用 /test。公开案例图不是所有平台均能得到同样结果的保证。

开发参考：[标准安装器](https://github.com/vercel-labs/skills) · [安装器支持的 Agent](https://github.com/vercel-labs/skills/blob/main/docs/agents.md)。本地安装器支持 --target 指定真实 Skill 目录。
