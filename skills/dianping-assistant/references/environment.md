# Environment Engine — 所有视觉任务共享

## 笔记门店人物图的光照（优先）

本节只用于 /note 新生成的真实门店人物图；/review 私人图和真实门店的 /photo 一律按 dianping-assistant 的 references/image-task.md 执行。先按门头或室内运行 environment_engine.py context --venue-selfie outdoor 或 indoor，传入本店经纬度及当地 IANA 时区，并用 --weather-state 指向这张图专用的新状态文件（放在私有任务目录）；用户说了到店时间就用 --time，没说才用现在。返回 3 时原样显示信息并停下图片；只有信息中带 weather_request 时，才可按 image-task.md 第 3 节的取回和保存要求代取，再保持其他参数不变，用同一个状态文件，按提示加 --time 和 --weather 重跑。文件不合格且还能再试时，程序会再次给出 weather_request；最多提交 2 次，没有再给出就停下。天气通过后会保存在状态文件里，结果丢失时用同一状态文件和 --time 重跑即可。不删除或更换状态文件来绕过限制。实景参考只提供建筑、招牌、空间和材质，光影按目标时刻统一重照。成片检查写齐原有七项及 target_time、solar_shadows、surface_reflections、venue_geometry、lamp_plausibility，执行 review --file checks.json --context context.json；没有太阳阴影时，确认未出现错误日照阴影后 solar_shadows 记 true。实拍优化、原图替换和明确沿用原光照用 source。


source 任务以真实照片光影为准，当前天气不能改变历史照片，也不能把创意图变成真实到店证明。文字任务无需运行。

## 选择模式
- source：真实照片优化、人物替换、要求保留原始光照的原场景合成。实际观察方向、色温、阴影、曝光及相机机位，将观察写入 --observation。拍摄时间及地点未证实时留空，不使用现在的天气替代。
- 门店人物图：/review 私人图和真实门店的 /photo 由 image_task.py 自动选择；/note 新生成的人物图使用 --venue-selfie。都不使用普通 outdoor 或 indoor。
- outdoor：明确的独立户外创意摄影、城市街拍、景点新时间创作；使用用户确认/可核实地点（经纬度）及当地时区，指定时间优先，否则当前当地时间。夜间同样使用该模式。
- indoor：独立室内创意摄影或明确要求改变创意场景时间；核实时间地点，窗向、窗帘、人工灯具仅在已知或明确创作假设时传入。未知不猜精确光束方向。无窗房间不添加窗光。
- studio：独立棚拍、纯色背景试穿、非摄影封面；按指定人工光设计，不强行获取天气。
- 固定虚拟住宅：继续执行 dianping-note 的 HOME V4 任务台账，太阳和天气计算共用本引擎。

## 必须实际执行（可用 Python 时）
找到 dianping-assistant/scripts/environment_engine.py；独立试穿插件也内置该共享支持文件（不增加入口技能）。SKILL_DIR 是包含这个脚本的 Skill 目录的完整路径，context.json 等文件也用私有任务目录里的完整路径。运行 context 并保存任务独立 context.json，再运行 prompt 并将完整指令与实际参考图传入宿主图像工具。例如：
```sh
python3 "SKILL_DIR/scripts/environment_engine.py" context --mode outdoor --latitude 39.9 --longitude 116.4 --timezone Asia/Shanghai > context.json
python3 "SKILL_DIR/scripts/environment_engine.py" prompt --file context.json
```
source 模式用 --observation "实际观察结论"；室内可附 --window-bearing 180 --curtain sheer --lamps floor（灯具名称和状态为明确假设）。请求失败自动重试一次。门店图，或使用真实地点的创意图，缺少坐标、时刻或天气时返回 3：原样显示信息并停下图片，不改用其他模式，也不通过删除地点绕过。完全虚构且没有真实地点的场景必须明确传入 --fictional，不查天气，光线注明为创作设定；查不到真实地点的资料时不得使用该参数。

出图后实际视觉检查 source_or_scene、light_direction、exposure、color_temperature、shadows、camera_consistency、provenance 七项，写 JSON 布尔值并运行 `python3 "SKILL_DIR/scripts/environment_engine.py" review --file checks.json --context context.json`。context 必须提供；/note 门店人物图写齐十二项。REPAIR 按原始参考修复并复检，最多两次；仍失败披露偏差。另须执行相应技能的身份、服装、商品和非目标区域等专项验收。检查记录是人工/AI视觉判断，不是像素级计算，也不能保证生成工具遵循指令。

## 多主体与物件
生成前列出主要可见主体、每件物体的材质、位置、所处直射或阴影区，以及谁握持、依靠、支撑或遮挡谁。把场景清单与现有环境提示一起传入生图。同一曝光下允许受不同光源、距离、遮挡影响；依材质核对玻璃折射、金属高光、花瓣透光、布料压痕。双手忙碌时采用固定机位。
生成后逐项观察成片，运行共享 scripts/scene_review.py，使用 references/environment.md 的格式。新增、删除、替换对象或修改图片后重建验收记录。失败项定位到具体物件或接触点，按原环境修复后复检。
指定自家宠物时，按资源解析顺序实际加载私有 assets/pets/PET-001/identity.jpeg 和 grooming.png，前者约束脸型眼距鼻口和比例，后者约束清洁梳理后的毛发；场景决定受光。用户本次指定的原图优先；需要的图缺失时说明并停下这张图。

scene.json 示例：{"subjects":{"手":"皮肤","花枝":"植物","瓶":"玻璃"},"relations":[["手","握持","花枝"],["瓶","支撑","花枝"]]}。清单纳入可见的承托面和重要反射体。运行 python3 "SKILL_DIR/scripts/scene_review.py" scene.json final.png > checks.json，按实际观察把每个 null 写为 true 或 false，再运行 python3 "SKILL_DIR/scripts/scene_review.py" scene.json final.png --review checks.json。原有环境及 HOME 门禁同时执行。
