# 统一 Environment Engine

统一 Skill 下所有视觉模块共享本环境策略；HOME V4 在具备固定住宅原图与可执行脚本时保留房间和任务门禁，复用同目录天气和太阳计算。其他场景在可运行脚本时执行 context、prompt、review 三个命令；无脚本挂载的网页环境走[执行说明](../skills/dianping-assistant/references/environment.md)里的等价原生直出、目视验收及最多两次失败恢复流程。真实原图光影优先；没有证据的窗向、灯状态、地理位置和拍摄时间不假定为事实。棚拍不依赖天气。

[执行说明](../skills/dianping-assistant/references/environment.md) · [环境计算源码](../skills/dianping-assistant/scripts/environment_engine.py)

## 测试记录
2026-11-30，Python 回归测试 28 项通过（含居家旧逻辑）。实际图像工具测试采用独立虚构场景与授权参考，非消费实拍。户外、室内、指定晚间使用 Open-Meteo 模型数据。独立棚拍和源图编辑不需要天气。

| 场景 | 实际人工/AI 视觉判断 | 生成次数 |
|---|---|---:|
| 冬日上午户外 | 可见直射光与地面影子，摄影机朝向未标定，不声称精确方位 | 1 |
| 室内混合光 | 首次多余灯具，修复后冷窗光及暖吊灯 | 2 |
| 夜街 | 首次面部过亮，修复后自然暗部、路灯侧逆光 | 2 |
| 棚拍试穿 | 柔光箱和一致投影 | 1 |
| 源图编辑 | AI 暗光测试底图仅修改毛衣颜色，保留环境光 | 1 |

视觉检查为主观核验，不是像素级物理验证。上述源图测试使用 AI fixture，不是现场照片。新生成的门店私人自拍（含 /review、/note、/photo）先按门头或室内选择 context --venue-selfie outdoor 或 indoor，传入门店经纬度及当地 IANA 时区。默认取运行时当地时间，用户指定时间用 --time。实景参考提供建筑、招牌和透视。按目标时刻统一重照人物、灯具、玻璃、车身与阴影，结合营业时间判断灯光合理性。检查成片后将 target_time、solar_shadows、surface_reflections、venue_geometry、lamp_plausibility 五项布尔值加入原有检查，执行 review --file checks.json --context context.json，REPAIR 时重新生成并复查。原图光影优先条款适用于实拍优化、原图人物替换或明确要求沿用拍摄光照的任务。测试照片不随源码公开。没有验证不同宿主的所有实际操作；引擎不能直接控制宿主图像工具，需由 Agent 执行指令、检查并修复。

## 快速使用与调试

普通用户可直接说「在北京，今天下午三点，创作一张冬日公园自拍」，无需手写命令。开发者在仓库根目录运行：

```sh
python3 skills/dianping-assistant/scripts/environment_engine.py context --mode outdoor --latitude 39.9 --longitude 116.4 --timezone Asia/Shanghai > context.json
python3 skills/dianping-assistant/scripts/environment_engine.py prompt --file context.json
```

| 模式 | 输入 | 行为 |
|---|---|---|
| source | 实际原图光源观察 | 保留原图，不请求当前天气 |
| outdoor | 确认地点、时区、指定时间（可选） | 太阳方位、高度、天气及昼夜 |
| indoor | 同上，已知或设定的窗向、窗帘、灯光 | 推导自然光及人工混合光，未知参数留空 |
| studio | 指定棚拍灯光 | 不依赖天气 |
| HOME V4 | 固定虚拟住宅、配置及授权参考 | 复用太阳天气计算，额外执行缓存和双阶段验收 |

程序生成摄影指令后由宿主图像工具执行。实际审图后将七项检查写成布尔 JSON，通用模式运行 `environment_engine.py review --file checks.json`；门店重照（`--venue-selfie`）须加入五项门店布尔字段并附带 `--context context.json` 运行；检查字段见[执行说明](../skills/dianping-assistant/references/environment.md)。无论脚本是否可执行，出图后均须执行等价的目视检查与最多两次失败恢复，不通过时披露具体偏差。天气数据是模型估计，图像并非实拍；无法运行脚本时按原生直出降级并明确标注。

## 云端部署核验（2026-11-30 历史拆包快照）

> 以下为 2026-11-30 拆分双包时期的历史快照；现行统一单包 `skills/dianping-assistant/` 含 17 个便携文件，可使用 `python3 scripts/sync_manifest.py --verify <installed_dir>` 做只读逐字节核对。

2026-11-30：大众点评助手 1.29.0、虚拟试穿助手 1.11.0 已在云环境加载。实际运行两套安装目录内脚本完成 HOME 离线计算、户外离线降级与棚拍提示生成冒烟测试；21 个业务文件与 GitHub 源码逐字节一致。不是跨宿主生图一致性保证。
