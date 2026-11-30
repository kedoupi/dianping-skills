# 安装与使用 / Getting started

[首页](../README.zh-CN.md) · [案例](examples.md) · [资源配置](configuration.md) · [兼容性](compatibility.md)

## 1. 选择安装方式

推荐一次安装四个 Skill，避免缺少协作模块。可直接让 Agent 安装仓库、阅读配置并检查工具能力，或使用：

```sh
npx skills add kedoupi/dianping-skills --skill '*'
```

另一方式：克隆仓库，然后在目标项目目录运行脚本（替换为实际仓库路径）：

```sh
python3 /path/to/dianping-skills/scripts/install.py --agent codex
python3 /path/to/dianping-skills/scripts/doctor.py
```

本地安装器支持 `--agent codex`、`--agent claude-code` 和 `--target /path/to/skills`。前两者默认写入当前项目的 .agents/skills 或 .claude/skills；加 `--global` 则以用户主目录为基准（仅在宿主支持该目录时使用）。现有同名目录会触发拒绝覆盖。更新时使用宿主或标准安装器提供的更新机制；手动更新前备份已有授权配置与资产并比对源码，勿删除私人数据。

## 2. 必需与可选能力

- 仅文案：Agent 可执行指令；如涉及未知门店事实，需要联网搜索。
- 门店调查：授权公开搜索；可选高德 Web Service Key。
- 图片：宿主需要图像生成/编辑能力并支持参考图；上传有权使用的原始图片。
- 私人虚拟人物：需要授权成年肖像；可选服装及表情数据库。
- 居家：需要相应固定房间参考；Python 3.9+ 可执行环境计算，联网时可用天气模型数据。

运行 doctor 检查配置，不会显示密钥。它不验证宿主的联网、生图或视觉能力。资源完整但工具缺失时，交付已完成部分并说明缺失。

## 3. 指令速查

快捷命令是聊天文本，不是所有客户端都会提供原生斜杠菜单。你也可以直接用自然语言表达。

| 指令 | 用途 |
|---|---|
| /review | 普通消费点评 |
| /note | 内容型笔记 |
| /diary | 居家心情笔记 |
| /cover | 封面或海报 |
| /photo | 独立私人创意自拍 |
| /replace | 授权照片中的目标人物创意替换 |
| /add | 追加同一事件素材，继承已有主题和穿搭 |
| /text | 仅文案 |
| /revise | 修改上一结果 |
| /test | 测试、联调和质量验收报告，可附业务指令 |
| /help | 命令与使用说明 |

例：`/test /diary 今天想在家安静休息｜仅文案`。不必固定使用字段或命令，明确限制优先。未提供真实消费感受时不会默认虚构好评。

## 4. 独立使用每个 Skill

- [dianping-assistant：点评与统一入口](skills/dianping-assistant.md)
- [venue-research：门店调查与背景采集](skills/venue-research.md)
- [dianping-note：笔记、封面、替换及日记](skills/dianping-note.md)
- [virtual-tryon-assistant：穿搭、表情及试穿](skills/virtual-tryon-assistant.md)

## 5. 第一次运行

1. 输入一条真实体验，先试仅文案模式。
2. 如需图片，上传授权参考图并确认宿主具备图像工具。
3. 使用 /test 检查实际素材、工具调用、验收与恢复记录。
4. 准备自己的私人资产目录：参照 [配置](configuration.md)。
5. 核对结果，自己决定是否发布；项目没有自动发布功能。

## 6. 常见问题

| 问题 | 处理 |
|---|---|
| 命令未出现在菜单 | 直接输入完整文本命令；检查 Skill 是否被宿主发现 |
| 找不到门店照片 | 更换合法公开来源或说明素材缺失；不将别店当成本店 |
| 没有生图工具 | 交付文案与可用真实素材，明确图像未完成 |
| 人物不一致 | 检查实际传入的授权身份参考；勿使用猜测身份 |
| 居家场景丢失 | 检查 HOME_ASSET_DIR 和 profile.json、房间图 |
| 天气不可用 | 使用宿主天气工具或明确未知；离线仍可算近似太阳位置 |
| 自动验收未通过 | 查看真实失败项和有限重试记录，不把未通过的结果写成成功 |

下一步：[具体案例](examples.md)。
