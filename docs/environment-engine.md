# 统一 Environment Engine

四个 Skill 共享环境策略；HOME V4 保留固定住宅的房间和任务门禁，调用相同天气和太阳计算。其他场景运行 context、prompt、review 三个命令。实拍优化和原图替换保留原图光影，门店私人摄影按目标时刻重照；没有证据的窗向、灯状态、地理位置和拍摄时间不假定为事实。棚拍不依赖天气。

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

视觉检查为主观核验，不是像素级物理验证。上述源图测试使用 AI fixture，不是现场照片。/review 私人图和真实门店的 /photo 使用[图片任务脚本](../skills/dianping-assistant/references/image-task.md)，按目标时刻重照并自动带入光照信息；/note 暂用 --venue-selfie。缺少必需数据时返回 3 并停止。Python 连不上 Open-Meteo 时，真实门店人物图可由宿主用给定地址取回原始 JSON，再由脚本核对；固定住宅和独立创意图不支持。测试照片不随源码公开。没有验证不同宿主的所有实际操作；引擎不能直接控制宿主图像工具，需由 Agent 执行指令、检查并修复。

## 快速使用与调试

普通用户可直接说「在北京，今天下午三点，创作一张冬日公园自拍」，无需手写命令。开发者在仓库根目录运行：

```sh
python3 skills/dianping-assistant/scripts/environment_engine.py context --mode outdoor --latitude 39.9 --longitude 116.4 --timezone Asia/Shanghai > context.json
python3 skills/dianping-assistant/scripts/environment_engine.py prompt --file context.json
```

| 模式 | 输入 | 行为 |
|---|---|---|
| source | 实际原图光源观察 | 保留原图，不请求当前天气 |
| --venue-selfie | 门店经纬度、时区、目标时间、实景参考及 --weather-state 状态文件 | 保留建筑与招牌，按目标时刻重照 |
| outdoor | 确认地点、时区、指定时间（可选） | 太阳方位、高度、天气及昼夜 |
| indoor | 同上，已知或设定的窗向、窗帘、灯光 | 推导自然光及人工混合光，未知参数留空 |
| studio | 指定棚拍灯光 | 不依赖天气 |
| HOME V4 | 固定虚拟住宅、配置及授权参考 | 复用太阳天气计算，额外执行缓存和双阶段验收 |

程序生成摄影指令后由宿主图像工具执行。实际审图后将七项检查写成布尔 JSON，运行 `environment_engine.py review --file checks.json --context context.json`；检查字段见[执行说明](../skills/dianping-assistant/references/environment.md)。天气数据是模型估计，图像并非实拍。无法运行脚本时停止图片任务。

## 云端部署核验

2026-11-30：大众点评助手 1.29.0、虚拟试穿助手 1.11.0 已在云环境加载。实际运行两套安装目录内脚本完成 HOME 离线计算、户外离线降级与棚拍提示生成冒烟测试；21 个业务文件与 GitHub 源码逐字节一致。不是跨宿主生图一致性保证。
