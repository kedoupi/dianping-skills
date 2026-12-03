# 快速开始

[项目首页](../README.md) · [使用手册](usage.md) · [案例](examples.md)

## 第一步：确认你要用在哪个 AI 助手

本项目是一套 Agent Skills，不是下载后双击打开的独立应用。

- **想写点评和生活笔记**：支持 Skills 的助手即可；只依赖你提供的信息时无需地图 Key 或图片工具。
- **想调查门店**：助手需要联网搜索能力。
- **想制作图片**：助手需要实际生图或编辑工具，并支持参考图。
- **想固定人物、服装或住宅**：使用自己的授权素材；公开仓库不包含私人图库。

[查看平台兼容性与验证情况](compatibility.md)。

## 第二步：安装

### 方式 A：让 AI 助手安装（推荐）

在支持 Agent Skills 的客户端说：

> 请安装 https://github.com/kedoupi/dianping-skills 中的 `dianping-assistant` Skill。安装好后检查是否能识别该 Skill、能否联网搜索和生成参考图。

### 方式 B：命令行安装

需要 Node.js 及网络：

```sh
npx skills add kedoupi/dianping-skills --skill dianping-assistant
```

这是通用安装器的使用方式；选择实际使用的宿主，确认安装提示。平台是否能生图取决于它已经提供的工具。

### 方式 C：本地 Python 安装

适用于 Codex、Claude Code，或明确知道目标 Skill 目录的用户。

```sh
git clone https://github.com/kedoupi/dianping-skills.git
```

在你希望使用 Skill 的目标项目目录调用上面仓库中的脚本，将路径替换为实际检出路径：

```sh
python3 /path/to/dianping-skills/scripts/install.py --agent codex
python3 /path/to/dianping-skills/scripts/doctor.py
```

Claude Code 换成 `--agent claude-code`；其他客户端可使用 `--target /path/to/skills`。默认安装在当前项目的 .agents/skills 或 .claude/skills；加 `--global` 使用用户主目录（需确认宿主支持该目录）。Python 3.9+ 用于共享环境计算和居家状态管理。安装器不覆盖原有 Skill，若目标目录残留此前拆分时期的旧 Skill 目录（`dianping-note`、`venue-research`、`virtual-tryon-assistant`），安装器仅打印迁移提示而不删除它们。已有版本通过宿主或标准安装器的更新机制维护，先保护自己的私人配置。

### 方式 D：网页端（ChatGPT / Claude / Grok 网页）

> 状态说明：本地打包生成与离线解包结构验收已测试；ChatGPT / Claude / Grok 三大网页端的平台上传导入与端到端运行待实测验证。

仓库提供了单包打包脚本，把统一后的 `dianping-assistant` 打成标准 `.zip` 压缩包与单文件网页指令：

```sh
python3 scripts/package.py
```

输出位于 `dist/`（已加入 `.gitignore`，不进入公开仓库）：
- **ChatGPT 网页端 / Claude 网页端**：上传 `dist/dianping-assistant.zip`。如自备私人授权素材，请先在仓库外准备仅含授权图片（`.png`/`.jpg`/`.jpeg`/`.webp`）与不含密钥的资源 JSON 的专用目录，再加 `--private-overlay /path/to/authorized-assets` 在本地打出 `dist/dianping-assistant-private.zip`（不要放入 `.env`、`dianping-private.json` 或 API Key 等本地配置，且 `--out-dir` 不能设在该目录内部；脚本会拒绝敏感字段与重名映射）。
- **Grok 网页端（Projects / 自定义指令）**：除上传 `.zip` 外，也可将 `dist/dianping-assistant-web-instructions.md` 直接导入 Project 指令或参考文件（单文件版仅内联 Markdown 规则，不含 Python 脚本）。

不同网页端自带的联网、Python 与参考图生图能力不同，详见 [平台兼容性说明](compatibility.md)。

## 第三步：第一次对话（不需要额外配置）

安装成功后，用自己的真实体验发一条仅文案任务：

> 帮我写条点评：吃了排骨，整体不错，就是有点吵。仅文案。

你应当收到一段自然点评草稿，没有凭空添加服务、价钱或实拍。然后试：

> /help

如果没有原生斜杠菜单，不影响直接输入文本；若没有识别到，查看宿主的 Skill 列表。

## 第四步：按需开通更多能力

- 查店：启用宿主搜索，高德 Key 可选。
- 图文：上传授权实拍或明确标识的创意参考，确认工具支持图片。
- 固定人物/居家：设置 [私人资源](configuration.md)。
- 想做验收：在任务前加 `/test`。

不必配置全部资料才能开始。doctor 只检查可选本地配置，不证明联网或图片功能可用。

## 常见问题

| 问题 | 怎么做 |
|---|---|
| 找不到斜杠命令 | 直接把完整命令或自然语言发送给助手；确认 Skill 已加载 |
| 没有生成图 | 检查宿主图片工具及实际参考输入；无法生图时如实获取文案 |
| 查不到店铺或照片 | 核对分店、使用合法可得来源；不要把相似门店当本店 |
| 想固定某个角色或家庭背景 | [配置授权参考](configuration.md)，缺失时不会保证身份或房间一致 |
| 想确认光照是否正确 | 用 `/test /photo …` 或 `/test /diary …`，检查场景模式、实际天气、时间和视觉验收；源图编辑无需当前天气 |
| 想按功能看指令示例 | [功能模块指南](skills/README.md) |

下一步：[使用手册：按需求选择任务](usage.md)。
