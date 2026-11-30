# 大众点评助手 · Dianping Skills

四个可协作的开源 Agent Skills，将真实消费记录、生活笔记、居家创意影像和虚拟穿搭串联为可复用的工作流。用户提供真实感受或授权素材，Agent 完成整理、检索、创作与验收。

[English](README.md) · [安装指南](docs/getting-started.md) · [案例展示](docs/examples.md) · [架构说明](docs/architecture.md)

[![CI](https://github.com/kedoupi/dianping-skills/actions/workflows/ci.yml/badge.svg)](https://github.com/kedoupi/dianping-skills/actions/workflows/ci.yml) [![MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

## 能做什么

| 能力 | 直接输入 | 交付 |
|---|---|---|
| 真实消费点评 | `/review 吃了排骨，味道不错，环境有点吵｜仅文案` | 自然口语点评 |
| 图文笔记 | `/note 根据我上传的咖啡馆照片写一篇笔记` | 标题、正文、标签、封面及实拍组 |
| 居家心情笔记 | `/diary 今天有点累，想安静地休息一下` | 真实心情文案、独立 AI 创意配图 |
| 私人摄影 | `/photo 根据授权参考图做私人创意人像` | 独立创意影像 |
| 虚拟试穿 | 提供授权成年人物与服装图 | 服装检索、搭配和试穿效果 |
| 门店研究 | 提供准确店名、地址或链接 | 分店核实、可查信息和素材来源 |

## 效果预览

| 固定空间的光照测试 | 虚拟穿搭示意 |
|---|---|
| ![AI 示例：早中晚虚拟客厅光照](docs/assets/cases/home-daylight-comparison.jpg) | ![AI 示例：服装与虚构模特](docs/assets/tryon-demo.jpg) |
| 左早晨纱帘、中午开帘、右夜间台灯 | 左服装、右虚拟穿搭 |

左图为作者授权公开的实际居家 AI 测试成品，右图为独立虚拟试穿示例；均非实拍。完整操作示例及项目所有者的匿名研发案例见 [案例展示](docs/examples.md)。

## 快速安装

把仓库链接发给 Agent：

> 安装 https://github.com/kedoupi/dianping-skills 的四个 Skill，读取配置文档并运行 doctor。

或者使用通用安装器（需要 Node.js 与网络）：

```sh
npx skills add kedoupi/dianping-skills --skill '*'
```

从本地仓库安装时，在目标项目目录执行：
```sh
python3 /path/to/dianping-skills/scripts/install.py --agent codex
python3 /path/to/dianping-skills/scripts/doctor.py
```

Claude Code 使用 `--agent claude-code`，其他方案见 [安装指南](docs/getting-started.md) 和 [兼容性](docs/compatibility.md)。

## 四个 Skill

| Skill | 职责 |
|---|---|
| [dianping-assistant](skills/dianping-assistant/SKILL.md) | 统一入口、真实点评与交付 |
| [venue-research](skills/venue-research/SKILL.md) | 门店与素材来源调查 |
| [dianping-note](skills/dianping-note/SKILL.md) | 笔记、封面、实拍优化与居家日记 |
| [virtual-tryon-assistant](skills/virtual-tryon-assistant/SKILL.md) | 授权人物、服装、表情与摄影 |

每个 Skill 均可独立调用，详细见 [四个 Skill 独立使用指南](docs/skills/README.md)。自然语言或快捷指令均可使用，完整指令表见 [安装与使用指南](docs/getting-started.md)。

## 居家光照模块

固定住宅六个房间，结合目标地点、当地时间、天气、太阳方位、窗口方向、窗帘、房门和人工照明。先生成环境光照参考，再创作独立的 AI 生活影像。

环境计算已提供 Python 3.9+ 脚本，支持 Open-Meteo 及离线模式；实际生图由宿主工具完成。通过 `HOME_ASSET_DIR` 配置授权私人场景。天气为模型数据，室内参数为模拟设定，不是测量结果，视觉仍可能有偏差。

[光照研究与实现](docs/home-lighting-research.md)

## 文档导航

- [安装及命令](docs/getting-started.md)
- [使用案例及配图](docs/examples.md)
- [资源配置](docs/configuration.md)
- [架构与职责](docs/architecture.md)
- [工作流](workflows/overview.md)
- [兼容性](docs/compatibility.md)
- [贡献说明](CONTRIBUTING.md) · [维护规范](docs/maintenance.md) · [更新日志](CHANGELOG.md)

## 开发和隐私

```sh
python3 -m unittest discover -s tests -v
python3 scripts/doctor.py
```

真实消费点评不虚构体验；AI 创意图与实拍独立标识，不自动发布。公开源码不包含私人肖像、住宅素材、图库及密钥。公开案例配图包含作者授权的实际 AI 测试成品和独立示意作品，不公开私人原始参考；来源见 [图片说明](docs/assets/README.md)。

[MIT 许可证](LICENSE)。与大众点评或高德无官方关联。

## HOME Engine V4

居家日记采用任务状态记录、严格上下文缓存指纹、程序化光照提示词及双阶段视觉验收。详见 [HOME Engine V4](docs/home-engine-v4.md)。
