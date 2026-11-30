# Environment Engine — 所有视觉任务共享

## 门店自拍时间规则（优先）

新生成的门店私人自拍（含 /review、/note、/photo）先按门头或室内选择 context --venue-selfie outdoor 或 indoor，传入门店经纬度及当地 IANA 时区。默认取运行时当地时间，用户指定时间用 --time。实景参考提供建筑、招牌和透视。按目标时刻统一重照人物、灯具、玻璃、车身与阴影，结合营业时间判断灯光合理性。检查成片后将 target_time、solar_shadows、surface_reflections、venue_geometry、lamp_plausibility 五项布尔值加入原有检查，执行 review --file checks.json --context context.json，REPAIR 时重新生成并复查。原图光影优先条款适用于实拍优化、原图人物替换或明确要求沿用拍摄光照的任务。


真实照片始终优先；当前天气不能改变历史照片，也不能把创意图变成真实到店证明。文字任务无需运行。

## 选择模式
- source：真实照片优化、人物替换、要求保留原始光照的原场景合成。实际观察方向、色温、阴影、曝光及相机机位，将观察写入 --observation。拍摄时间及地点未证实时留空，不使用现在的天气替代。
- outdoor：明确的独立户外创意摄影、城市街拍、景点新时间创作；使用用户确认/可核实地点（经纬度）及当地时区，指定时间优先，否则当前当地时间。夜间同样使用该模式。
- indoor：独立室内创意摄影或明确要求改变创意场景时间；核实时间地点，窗向、窗帘、人工灯具仅在已知或明确创作假设时传入。未知不猜精确光束方向。无窗房间不添加窗光。
- studio：独立棚拍、纯色背景试穿、非摄影封面；按指定人工光设计，不强行获取天气。
- 固定虚拟住宅：继续执行 dianping-note 的 HOME V4 任务台账，太阳和天气计算共用本引擎。

## 必须实际执行（可用 Python 时）
找到 dianping-assistant/scripts/environment_engine.py；独立试穿插件也内置该共享支持文件（不增加入口技能）。运行 context 并保存任务独立 context.json，再运行 prompt 并将完整指令与实际参考图传入宿主图像工具。例如：
```sh
python3 environment_engine.py context --mode outdoor --latitude 39.9 --longitude 116.4 --timezone Asia/Shanghai > context.json
python3 environment_engine.py prompt --file context.json
```
source 模式用 --observation "实际观察结论"；室内可附 --window-bearing 180 --curtain sheer --lamps floor（灯具名称和状态为明确假设）。无有效位置或天气时不编造，标注降级；联网查询失败自动重试一次，仍失败可用宿主天气作辅助，不伪称模型数据。不得因环境计算而要求用户补充非关键字段。

出图后实际视觉检查 source_or_scene、light_direction、exposure、color_temperature、shadows、camera_consistency、provenance 七项，写 JSON 布尔值并运行 `python3 environment_engine.py review --file checks.json`。REPAIR 按原始参考修复并复检，最多两次；仍失败披露偏差。另须执行相应技能的身份、服装、商品和非目标区域等专项验收。无 Python 时人工执行同样策略并披露未运行程序。检查记录是人工/AI视觉判断，不是像素级计算，也不能保证生成工具遵循指令。

## 多主体与物件
生成前列出主要可见主体、每件物体的材质、位置、所处直射或阴影区，以及谁握持、依靠、支撑或遮挡谁。把场景清单与现有环境提示一起传入生图。同一曝光下允许受不同光源、距离、遮挡影响；依材质核对玻璃折射、金属高光、花瓣透光、布料压痕。双手忙碌时采用固定机位。
生成后逐项观察成片，运行共享 scripts/scene_review.py，使用 references/environment.md 的格式。新增、删除、替换对象或修改图片后重建验收记录。失败项定位到具体物件或接触点，按原环境修复后复检。
指定自家宠物时，按资源解析顺序实际加载私有 assets/pets/PET-001/identity.jpeg 和 grooming.png，前者约束脸型眼距鼻口和比例，后者约束清洁梳理后的毛发；场景决定受光。缺失时使用用户指定原图或说明缺失。

scene.json 示例：{"subjects":{"手":"皮肤","花枝":"植物","瓶":"玻璃"},"relations":[["手","握持","花枝"],["瓶","支撑","花枝"]]}。清单纳入可见的承托面和重要反射体。运行 python scene_review.py scene.json final.png > checks.json，按实际观察把每个 null 写为 true 或 false，再运行 python scene_review.py scene.json final.png --review checks.json。原有环境及 HOME 门禁同时执行。
