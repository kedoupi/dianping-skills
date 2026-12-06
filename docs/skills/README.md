# 功能模块使用指南

[首页](../../README.md) · [案例](../examples.md) · [安装](../getting-started.md) · [统一入口源码](../../skills/dianping-assistant/SKILL.md)

全部能力已收拢到单一自包含的 `dianping-assistant` Skill 中，无需分别安装或记住多个内部名称。安装或导入 `dianping-assistant` 后，直接用自然语言或快捷指令说出需求即可；也可按下面四大功能场景按需单独调用（不要求跑完整流程）。

| 功能模块 | 独立任务 | 详细指南 | 对应参考 |
|---|---|---|---|
| 普通点评与总入口 | 普通点评、分流、补图、修订、测试 | [普通点评](dianping-assistant.md) | [`review.md`](../../skills/dianping-assistant/references/review.md) |
| 门店调查与取图 | 核验店铺、找真实背景、只收集资料 | [门店调查](venue-research.md) | [`venue.md`](../../skills/dianping-assistant/references/venue.md) |
| 内容笔记与居家 | 笔记、封面、多图、角色替换、居家日记 | [内容笔记](dianping-note.md) | [`note.md`](../../skills/dianping-assistant/references/note.md) |
| 虚拟试穿与视觉 | 查服装、选表情、虚拟试穿、私人摄影 | [虚拟试穿](virtual-tryon-assistant.md) | [`visual.md`](../../skills/dianping-assistant/references/visual.md) |

仅需要其中一种能力（如仅文案、仅查店或仅推荐穿搭）时可直接单独执行，不必运行其余分支。真实消费记录与明确标识的 AI 创意影像独立；不自动发布。所有视觉任务共享[环境光照引擎](../environment-engine.md)。

> 注：`dianping-note.md`、`venue-research.md`、`virtual-tryon-assistant.md` 沿用统一收拢前的兼容文件名以保持外部链接不断链，对应能力均已并入单一 `dianping-assistant` Skill。
