# 架构 / Architecture

[首页](../README.md) · [工作流](../workflows/overview.md)

本项目不是独立运行的 SaaS 或图片 API。单一自包含的 `dianping-assistant` Skill（1 个入口 `SKILL.md` + 8 个单一职责模块）定义工作行为，宿主提供模型、搜索、文件和生图能力。同目录 Python 脚本在当前会话可挂载执行时提供确定性的安装检查、POI 查询、机位选择、水印门禁与环境计算；无脚本挂载的网页宿主则走等价的原生直出与目视恢复路径。打包脚本按目标平台导出 `.zip` 与单文件网页指令。

```mermaid
flowchart TD
 U["用户输入"] --> A["dianping-assistant/SKILL.md"]
 A --> R["references/review.md & note.md"]
 A --> V["references/venue.md"]
 A --> C["references/resources.md & visual.md"]
 A --> H["references/home-diary.md (HOME V4 冻结)"]
 R --> E["references/environment.md & watermark.md"]
 V --> E
 C --> E
 H --> E
 E --> O["文案与独立影像"]
```

## 组件

| 模块 | 文件 / 目录 | 责任 |
|---|---|---|
| 统一入口 | `skills/dianping-assistant/SKILL.md` | 意图分流、宿主能力分级、命令表与模块索引 |
| 点评文案 | `references/review.md` | 真实消费点评、人设语气、事实核对与文案恢复 |
| 笔记与换人 | `references/note.md` | 多图笔记、封面海报、同组穿搭锁定与角色替换流程 |
| 门店调查 | `references/venue.md`、`scripts/amap_poi.py` | 精确分店、来源可信度、高德 POI 恢复、S–F 等级 |
| 资源与视觉 | `references/resources.md`、`references/visual.md`、`scripts/camera_direction.py` | 统一资源解析、服装/表情/宠物参考、机位、融图与视觉恢复 |
| 共享环境 | `references/environment.md`、`scripts/environment_engine.py`、`scripts/scene_review.py` | 太阳、天气、门店时刻重照、多主体物件验收 |
| 水印门禁 | `references/watermark.md`、`scripts/watermark_gate.py`、`scripts/local_repair.py` | 自动水印检查、授权叠层修复与终图 `DELIVER` 门禁 |
| 固定住宅 | `references/home-diary.md`、`scripts/home_lighting.py`、`scripts/home_workflow.py` | 房间光源、缓存指纹与双阶段验收，同级复用环境计算 |
| 运维与打包 | `scripts/install.py`、`scripts/doctor.py`、`scripts/package.py`、`scripts/sync_manifest.py` | 安装、配置体检、跨平台 `.zip`/网页指令打包、源码清单与安装副本校验 |
| 回归 | `tests/` | 软件层确定性、结构防断链与打包测试，不等同于生图视觉测试 |

## 事实与视觉的分离

真实消费信息来自用户体验与核验的门店资料；真实照片保留原内容，创意图独立标识。图像工作流读取实际可用参考，不把搜索结果名称当作已经使用的图片。

居家模式独立于门店研究：具备 `HOME_ASSET_DIR` 完整固定住宅素材与可执行脚本时走两阶段分层与门禁流程，未挂载脚本或缺少/无法传入固定住宅素材时走通用居家创意直出流程并按实际原因分别披露，均独立标明非实拍（详见 [居家笔记规范](../skills/dianping-assistant/references/home-diary.md) 与 [HOME Lighting 研究](home-lighting-research.md)）。

## 数据与发布

公开仓库保存业务源码、文档和独立公开示例。运行配置、个人肖像、第三方图库及私人住宅资产在授权本地资源或私人插件 overlay 中。部署从已验证 GitHub 源码构建；文档变更不必发布私人插件，业务源码变更按 [维护规范](maintenance.md) 同步。


HOME diary V4: [deterministic task workflow and regression case](../docs/home-engine-v4.md).


统一环境光照的场景选择、限制及实测结果： [Environment Engine](../docs/environment-engine.md)。
