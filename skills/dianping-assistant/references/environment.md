# 统一环境光照引擎（所有视觉任务共享）

真实照片始终优先；当前天气不能改变历史照片，也不能把创意图变成真实到店证明。文字任务与仅资料调查无需运行。

## 1. 门店摄影时间规则（新生成门店私人摄影优先）
- **当前会话可直接运行脚本时**：新生成的门店私人摄影（含 `/review`、`/note`、`/photo`）先按门头或室内运行 `python3 scripts/environment_engine.py context --venue-selfie outdoor` 或 `indoor`，传入门店经纬度及当地 IANA 时区。默认取运行时当地时间，用户指定时间用 `--time`。检查成片后将 `target_time`、`solar_shadows`、`surface_reflections`、`venue_geometry`、`lamp_plausibility` 五项布尔值加入原有 7 项，执行 `python3 scripts/environment_engine.py review --file checks.json --context context.json`，REPAIR 时重新生成并复查。
- **无脚本挂载 / 原生直出路径**：无法在当前会话直接执行 `scripts/environment_engine.py` 时，直接采用宿主搜索/时间推理确定当地时段、太阳大致方向与门店营业状态，把目标时刻光影写入生图提示，并在出图后严格执行第 3 节的「双轨共用目视验收与失败恢复」（包含门店重照对应的 5 项观察），标注 `未运行脚本门禁（原生直出）`，**不阻塞出图**。
- 实景参考提供建筑、招牌和透视；按目标时刻统一重照人物、灯具、玻璃、车身与阴影，并结合营业时间判断灯光合理性。普通探店机位同时联动 `references/visual.md` 第 3 节自适应机位选择。
- 实拍优化、原图人物替换或明确要求沿用拍摄光照的任务，不走本节重照，改走下方 `source` 模式与 `references/visual.md`「原图光影优先」。

## 2. 四种通用模式与固定虚拟住宅
- **`source`**：真实照片优化、人物替换、要求保留原始光照的原场景合成。实际观察方向、色温、阴影、曝光及相机机位，将观察写入 `--observation`；拍摄时间及地点未证实时留空，不使用现在天气替代。
- **`outdoor`**：明确的独立户外创意摄影、城市街拍、景点新时间创作（含夜间）。使用用户确认或可核实地点（经纬度）及当地时区；指定时间优先，否则当前当地时间。
- **`indoor`**：独立室内创意摄影或明确要求改变创意场景时间。核实时间地点；窗向、窗帘、人工灯具仅在已知或明确创作假设时传入，未知不猜精确光束方向，无窗房间不添加窗光。
- **`studio`**：独立棚拍、纯色背景试穿、非摄影封面。按指定人工光设计，不强行获取天气。
- **固定虚拟住宅**：继续执行 `references/home-diary.md` 的 HOME Engine V4 任务台账，太阳位置与 Open-Meteo 天气计算共用本引擎。

## 3. 脚本执行与原生直出双轨
- **当前会话可直接运行 `scripts/environment_engine.py` 时**：生成任务独立 `context.json` 并取回完整环境指令，与实际参考图一并传入宿主图像工具，例如：
  ```sh
  python3 scripts/environment_engine.py context --mode outdoor --latitude 39.9 --longitude 116.4 --timezone Asia/Shanghai > context.json
  python3 scripts/environment_engine.py prompt --file context.json
  ```
  - `source` 模式传 `--observation "实际观察结论"`；`indoor` 可附 `--window-bearing 180 --curtain sheer --lamps floor`（灯具名称与状态为明确假设）。
  - 无有效位置或天气时不编造，标注降级；Open-Meteo 查询失败会自动重试一次，仍失败可用宿主天气作辅助，不伪称模型数据。不得因环境计算而追问用户非关键字段。
  - 视觉检查结果写入 JSON 布尔值并执行：通用模式运行 `python3 scripts/environment_engine.py review --file checks.json`；门店目标时刻重照（`--venue-selfie outdoor|indoor`）须同时加入第 1 节五项门店布尔字段并运行 `python3 scripts/environment_engine.py review --file checks.json --context context.json`（省略 `--context` 时不会激活门店五项强制校验）。
- **无脚本挂载 / 原生直出路径**：当 `scripts/environment_engine.py` 在当前会话未挂载或无法运行时，直接用宿主天气/搜索工具确认或按已知条件写明光影、色温、阴影与摄影机位观察结论，连同可用参考图直接传给宿主生图/编辑工具，并简要标注 `未运行脚本门禁（原生直出）`，不得因为缺少 Python 挂载而放弃出图或报错。
- **双轨共用出图后目视验收与失败恢复（脚本与原生环境均须执行）**：无论是否运行脚本，出图后都**必须**人工实际目视核对 `source_or_scene`、`light_direction`、`exposure`、`color_temperature`、`shadows`、`camera_consistency`、`provenance` 七项（门店目标时刻重照另加 `target_time`、`solar_shadows`、`surface_reflections`、`venue_geometry`、`lamp_plausibility` 五项，如夜间场景出现白天阳光或明显错位光源必须判未通过）。发现偏差须调用修复或按原始参考重新生成（`REPAIR`/`REGENERATE`，最多两次恢复并复检）；全部通过后交付，达上限仍未通过时保留最佳候选并如实披露具体光影偏差。检查记录属于人工/AI 视觉判断，不保证所有宿主生图工具必遵循每条指令。

## 4. 多主体与物件交互验收
- 生成前列出主要可见主体、每件物体的材质、位置、所处直射或阴影区，以及谁握持、依靠、支撑或遮挡谁，把场景清单与环境提示一并传入生图。
- 同一曝光下允许受不同光源、距离、遮挡影响；依材质核对玻璃折射、金属高光、花瓣透光、布料压痕。双手忙碌时按 `references/visual.md` 采用固定机位（无安全空间时说明）。指定自家宠物时按 `references/resources.md` 加载宠物双图参考。
- **双轨共同目视验收与恢复**：出图后逐个观察每个主体与接触关系（握持、遮挡、透光、比例），若发现手部穿模、错误支撑或主体缺失须按原环境局部修复后复检（最多两次，仍异常则披露）；新增、删除、替换对象或修改图片后必须重建验收记录。
- **当前会话可直接运行 `scripts/scene_review.py` 时**，同步通过脚本固化验收记录：
  ```json
  {"subjects": {"手": "皮肤", "花枝": "植物", "瓶": "玻璃"}, "relations": [["手", "握持", "花枝"], ["瓶", "支撑", "花枝"]]}
  ```
  清单纳入可见承托面与重要反射体。运行 `python3 scripts/scene_review.py scene.json final.png > checks.json`，按实际观察将每个 `null` 写为 `true` 或 `false`，再运行 `python3 scripts/scene_review.py scene.json final.png --review checks.json`。原有环境及 HOME 门禁同时执行。当前会话不可运行 `scripts/scene_review.py` 时，直接按上述双轨目视验收与恢复流程确认后交付，不要求执行该脚本。
