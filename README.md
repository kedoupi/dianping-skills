# 大众点评助手 · Dianping Skills

普通探店私人摄影自动选择手机自拍或朋友视角（餐桌、咖啡及低落情绪优先朋友视角），使用门店当地时间，可指定拍摄时间和机位。

**把真实消费体验、生活感受和照片，整理成可以自己审核发布的点评与生活笔记。**

这是一套开源 AI 助手工作流（现已合并为单一自包含的 `dianping-assistant` Skill）。你可以在支持 Agent Skills 的本地客户端或网页端使用它：说一句自己的感受、发一张照片，或者提供想调查的门店名称，不需要自己编写提示词。

[快速开始](docs/getting-started.md) · [怎么使用](docs/usage.md) · [实际案例](docs/examples.md) · [English](README.en.md)

[![CI](https://github.com/kedoupi/dianping-skills/actions/workflows/ci.yml/badge.svg)](https://github.com/kedoupi/dianping-skills/actions/workflows/ci.yml) [![MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

## 你可以用它做什么？

| 我想…… | 直接告诉助手 | 会得到什么 |
|---|---|---|
| 写一条点评 | 吃了排骨，整体不错，就是有点吵 | 基于真实感受的点评草稿 |
| 发一篇图文笔记 | 根据这几张照片写一篇探店笔记 | 标题、正文、话题、封面及配图 |
| 先了解一家店 | 查一下这家店的资料和环境 | 核实后的资料、来源和可用素材 |
| 记录今天的心情 | 今天有点累，想安静地待一会儿 | 生活随笔及可选 AI 创意影像 |
| 看一套衣服的搭配效果 | 根据人物和服装参考图试穿 | 使用授权参考的虚拟穿搭效果 |
| 做私人创意摄影 | 用我提供的参考做一张居家创意图 | 独立标识的 AI 创意影像 |

只想写文字？加上「仅文案」。只想收集资料、推荐穿搭或制作封面？也可以单独执行，不用跑完整流程。

## 统一环境光照

所有图像任务按场景选择真实原图、室内、户外、棚拍或固定住宅光照策略；创意摄影可按当地天气和太阳位置推导，原图编辑保留已有光影。直接指定地点与拍摄时间即可，例如「北京，下午三点，虚构公园自拍」。[技术与实测说明](docs/environment-engine.md)。

## 看看效果

### 真实体验 → 点评

**作者实际输入：** 徐家屯铁锅炖（亦庄店），吃了排骨，整体不错，环境有点吵，仅文案。

**文案示例：** 这次吃的是排骨，整体还不错。就是店里有点吵，想安静聊天的话可能不太合适。单纯想吃顿饭，我觉得还是可以的。

不需要提供模板，也不会替你编造价格、排队或服务体验。

### 图文笔记与虚拟试穿

<img src="docs/assets/note-cover-demo.jpg" alt="独立 AI 生活笔记封面示例" width="260"> <img src="docs/assets/tryon-demo.jpg" alt="独立 AI 虚拟试穿概念图" width="390">

左：独立 AI 主题封面示意；右：虚拟试穿概念示意。两张均为非实拍公开示例；历史案例的原始个人参考不公开。

### 固定房间 → 多种光线

![作者实际完成的三种光照测试，均为 AI 创意影像](docs/assets/cases/home-daylight-comparison.jpg)

固定空间下的早晨、中午、夜间创意测试；结合地点、时间、天气、窗向、窗帘及灯具推导光照条件。图像仍可能存在光影偏差。

[查看所有案例，包括探店、门店调查和虚拟试穿 →](docs/examples.md)

## 三步开始使用

**1. 安装到你已有的 AI 助手。**

- **本地客户端（Claude Code / Codex / Cursor 等）**：对助手发送：

> 帮我安装 https://github.com/kedoupi/dianping-skills 中的 dianping-assistant Skill，检查可用能力，然后教我使用。

也可以用终端安装（需要 Node.js 和网络）：

```sh
npx skills add kedoupi/dianping-skills --skill dianping-assistant
```

- **网页端（ChatGPT / Claude / Grok 网页；2026-12-04 已改版为可执行脚本优先、无挂载时原生直出的双轨执行，并在 ChatGPT 项目 `6.2 Sol 高` 完成图文实测，Claude / Grok 已于改版前验证公开包导入与对话；各宿主档位、沙盒与未测私包说明见兼容性说明）**：运行打包脚本生成单包压缩文件与单文件指令版，再按[安装指南](docs/getting-started.md)上传或导入：

```sh
python3 scripts/package.py
# 输出：dist/dianping-assistant.zip 与 dist/dianping-assistant-web-instructions.md
```

**2. 发第一条需求。** 推荐先从不需要图片工具的任务开始：

> 帮我写条点评：吃了排骨，整体不错，就是有点吵。仅文案。

**3. 需要图片时，再上传授权照片或配置个人参考素材。** 门店调查需要联网搜索；图片功能需要宿主支持参考图的生图/编辑工具。普通文案不需要额外 API Key。

本项目不是一个独立网站、App 或通用生图 API，也不会自动登录或发布点评。详见 [安装指南](docs/getting-started.md)、[支持的环境](docs/compatibility.md)。

## 文档导航

| 我现在需要 | 去哪里 |
|---|---|
| 首次安装、确认是否能用 | [快速开始](docs/getting-started.md) |
| 不知道该怎么说、想看完整指令 | [使用手册](docs/usage.md) |
| 想看真实案例和图文效果 | [案例库](docs/examples.md) |
| 只使用其中某项能力 | [功能模块按需使用](docs/skills/README.md) |
| 配个人服装、表情、住宅或地图资源 | [资源配置](docs/configuration.md) |
| 开发、研究、贡献或维护 | [开发者文档入口](docs/README.md#开发者) |

## 关于功能模块

全部能力已收拢到单一自包含 Skill [dianping-assistant](skills/dianping-assistant/SKILL.md) 中。你不需要记住模块或命令名称，直接说需求即可自动分流，也可以通过文本命令单独触发：

| 模块 | 职责 |
|---|---|
| [点评助手](docs/skills/dianping-assistant.md) | 写点评、任务分流、修改及交付 |
| [门店调查](docs/skills/venue-research.md) | 核对分店与可信素材 |
| [笔记助手](docs/skills/dianping-note.md) | 封面、多图、实拍优化、居家日记 |
| [虚拟试穿](docs/skills/virtual-tryon-assistant.md) | 授权人物、服装、表情与摄影 |

## 使用与隐私

真实体验是点评的依据；生成图应明确标识为 AI 创意影像，不能充当真实消费或实拍凭证。用户自行审核和发布。私人素材、密钥和个人配置不随开源仓库分发。公开例图来源见 [图片说明](docs/assets/README.md)。

[MIT 许可证](LICENSE) · [贡献指南](CONTRIBUTING.md) · [更新日志](CHANGELOG.md)。本项目与大众点评、高德无官方关联。

多物件创作支持插花、打扫、做饭、阅读与宠物陪伴。见[交互验收](skills/dianping-assistant/references/environment.md)。

自动水印检查默认开启：优先无水印授权素材；自动局部修复已授权叠层，保留第三方署名和溯源标识。详见 [规则](skills/dianping-assistant/references/watermark.md)。
