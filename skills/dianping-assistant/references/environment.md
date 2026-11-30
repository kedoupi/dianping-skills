# Environment Engine — 所有视觉任务共享

真实照片始终优先；当前天气不能改变历史照片，也不能把创意图变成真实到店证明。文字任务无需运行。

## 选择模式
- source：真实照片优化、人物替换、原场景合成、基于真实门店照片的私人自拍。实际观察方向、色温、阴影、曝光及相机机位，将观察写入 --observation。拍摄时间及地点未证实时留空，不使用现在的天气替代。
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
