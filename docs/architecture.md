# 架构 / Architecture

[首页](../README.md) · [工作流](../workflows/overview.md)

本项目不是独立运行的 SaaS 或图片 API。四个 Agent Skills 定义工作行为，宿主提供模型、搜索、文件和生图能力。可选 Python 脚本执行确定性的安装检查、POI 查询以及环境计算。

```mermaid
flowchart TD
 U["用户输入"] --> A["dianping-assistant"]
 A --> V["venue-research"]
 A --> N["dianping-note"]
 A --> C["virtual-tryon-assistant"]
 A --> E["共享环境引擎"]
 V --> E
 N --> E
 C --> E
 N --> L["HOME V4 房间适配"]
 L --> E
 E --> Q["事实与素材检查"]
 Q --> O["文案与独立影像"]
```

## 组件

| 模块 | 文件 / 目录 | 责任 |
|---|---|---|
| 统一入口 | skills/dianping-assistant | 意图分流，真实点评，素材及验收 |
| 门店 | skills/venue-research | 准确分店、来源可信度、授权背景 |
| 笔记 | skills/dianping-note | 多图内容、创意封面、居家心情模式 |
| 视觉 | skills/virtual-tryon-assistant | 授权身份参考、服装、表情 |
| 共享环境 | skills/dianping-assistant/scripts/environment_engine.py | 太阳、天气、场景策略、提示与视觉检查记录 |
| 固定住宅 | skills/dianping-note/scripts/home_lighting.py、home_workflow.py | 房间光源、缓存与阶段验收，复用共享计算 |
| 运维 | scripts | 安装、doctor、源码哈希清单 |
| 回归 | tests | 软件层确定性测试，不等同于生图视觉测试 |

## 事实与视觉的分离

真实消费信息来自用户体验与核验的门店资料；真实照片保留原内容，创意图独立标识。图像工作流读取实际可用参考，不把搜索结果名称当作已经使用的图片。

居家模式独立于门店研究，使用私人固定场景与环境计算结果。详细流程参见 [HOME Lighting 研究](home-lighting-research.md)。

## 数据与发布

公开仓库保存业务源码、文档和独立公开示例。运行配置、个人肖像、第三方图库及私人住宅资产在授权本地资源或私人插件 overlay 中。部署从已验证 GitHub 源码构建；文档变更不必发布私人插件，业务源码变更按 [维护规范](maintenance.md) 同步。


HOME diary V4: [deterministic task workflow and regression case](../docs/home-engine-v4.md).


统一环境光照的场景选择、限制及实测结果： [Environment Engine](../docs/environment-engine.md)。
