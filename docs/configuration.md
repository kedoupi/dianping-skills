# 按需配置自己的资源

[首页](../README.md) · [快速开始](getting-started.md) · [使用手册](usage.md)

**如果你只需要写文案，不必配置本页的任何资源。** 先使用自己的真实感受试运行，再选择需要的能力。

## 1. 我需要哪些配置？

| 目标 | 需要准备 | 是否必需 |
|---|---|---|
| 普通点评、心情文字 | 真实体验、感受或用户授权照片 | 不需要额外配置 |
| 门店调查 | 宿主搜索；高德 Web Service Key | 高德 Key 可选 |
| 固定人物创意摄影 | 授权成年人物参考图 | 保持固定身份时需要 |
| 服装、表情检索 | 自己的授权图库 JSON | 使用指定图库时需要 |
| 固定虚拟住宅 | 房间图、布局图、场景配置 | 固定房间图片任务需要 |

上传当前任务的授权素材可以直接使用，不一定要建立长期图库。图像工具由宿主提供，不在本仓库内。

## 2. 配置方式

优先使用本次明确上传的授权文件或项目资源。长期使用时，将自己的配置放在私人目录，并让宿主读取环境变量或支持的私有资源配置。

macOS / Linux 示例（替换为自己的实际路径）：

```sh
export CHARACTER_REFERENCE_PATH="/path/to/my-private/portrait.webp"
export COSTUME_DATASET_PATH="/path/to/my-private/costumes.json"
export EXPRESSION_DATASET_PATH="/path/to/my-private/expressions.json"
export HOME_ASSET_DIR="/path/to/my-private/home"
python3 scripts/doctor.py
```

Windows PowerShell 使用 `$env:变量名 = "值"`。.env.example 是模板，不会自动加载；路径建议使用绝对路径。不要把私人目录、密钥或资源地址提交公开仓库。

## 3. 配置项速查

| 变量 | 用途 |
|---|---|
| AMAP_WEB_SERVICE_KEY | 高德开放平台 Web Service Key |
| CHARACTER_REFERENCE_PATH | 授权成年人物参考 |
| COSTUME_DATASET_PATH | 授权服装 JSON，数组记录 id/cat/ti/zh/en/kw/t/m/i/o |
| EXPRESSION_DATASET_PATH | 授权表情 JSON，数组记录 id/cat/ti/zh/en/angles |
| COSTUME_IMAGE_BASE_TO | 服装 t/o 图片授权根地址 |
| COSTUME_IMAGE_BASE_MI | 服装 m/i 图片授权根地址 |
| EXPRESSION_IMAGE_BASE_OT | 表情 o/t 图片授权根地址 |
| EXPRESSION_IMAGE_BASE_I | 表情 i 图片授权根地址 |
| HOME_ASSET_DIR | 授权私人住宅目录 |

无图库时可自然搭配服装和表情，不编造编号。无法取得有效服装原图时可使用真实记录描述并说明；无授权人物参考时不能保证身份一致。详见 [虚拟试穿指南](skills/virtual-tryon-assistant.md)。

### 高德地图

可在 [高德开放平台](https://lbs.amap.com/) 申请 Web Service Key，配置后可单独试运行：

```sh
python3 skills/dianping-assistant/scripts/amap_poi.py "门店名称" --city "城市"
```

无 Key 仍可使用宿主合法公开搜索。

## 4. 居家心情笔记（创意模式）

先准备授权的固定虚拟住宅参考。一种私人目录结构如下：

```text
home/
  profile.json
  layout.png
  living.png
  bedroom.png
  kitchen.png
  bathroom.png
  dining.png
  wardrobe.png
```

将 HOME_ASSET_DIR 指向此目录，或者放在安装后的 `dianping-assistant/assets/home` 私有目录。

profile.json 示例（虚构设计，坐标为北京城市示意值，不代表私人住址；不包含实际场景图片）：

```json
{
  "id": "my-fictional-home",
  "latitude": 39.9,
  "longitude": 116.4,
  "timezone": "Asia/Shanghai",
  "room_files": {
    "living": "living.png",
    "bedroom": "bedroom.png",
    "kitchen": "kitchen.png",
    "bathroom": "bathroom.png",
    "dining": "dining.png",
    "wardrobe": "wardrobe.png"
  },
  "rooms": {
    "living": {
      "windows": [180],
      "lamps": {"ceiling": [4000, "overhead"], "floor": [2700, "near sofa"]},
      "indirect": null
    }
  }
}
```

rooms 可选，用于覆盖脚本默认窗向、灯具和相邻借光设定；未覆盖的房间使用默认模型。配置应与你实际授权的虚拟场景图一致。纬度、经度、时区只用于创作天气/太阳计算，不会从 IP 猜测你的住所。灯光参数为模拟输入，不是实测数据。仅文案无需住宅配置。

[实际案例](examples.md#3-项目所有者案例居家心情日记) · [光照研究](home-lighting-research.md) · [V4 实现](home-engine-v4.md)。

## 5. 其他摄影场景的光照参数

不需要额外 API Key。室内、户外创意摄影使用用户确认的地点与当地时区；指定时间优先。Open-Meteo 模型查询失败会重试，仍不可用时明确降级。窗向、窗帘及灯具状态仅按已知信息或明确创作假设输入；不知道就留空。原图编辑保留原有曝光，棚拍按指定灯光。

例如：「在北京，今天下午三点，生成一张独立 AI 公园自拍，按天气和太阳方向处理光线」。详见 [共享环境引擎](environment-engine.md)。

## 6. 宿主不支持环境变量怎么办？

可在已安装 Skill 的私人 assets/resource-config.json 中配置同名键，路径相对于配置文件或明确项目目录；授权数据集可使用合法 HTTPS JSON。也可使用对应 Skill 私有 assets/portrait.webp、costumes.json、expressions.json 作为备用。显式项目上传优先（包括在 ChatGPT / Grok 项目来源区上传的授权人物与带随机哈希后缀的服装 JSON）。对于需要在 ChatGPT / Claude 网页端尝试随 `.zip` 导入私人资源的场景，请在仓库外单独准备仅包含授权图片（`.png`/`.jpg`/`.jpeg`/`.webp`）与不含密钥的资源 JSON（如 `costumes.json`、`expressions.json`、`home/profile.json`）的专用目录，在本地通过 `python3 scripts/package.py --private-overlay /path/to/authorized-assets` 打入本地 `dist/dianping-assistant-private.zip`（勿上传公开仓库）。切勿指向包含 `.env`、`dianping-private.json` 或 API Key 的本地配置目录，且 `--out-dir` 不能位于该 overlay 目录内部；打包脚本也会自动拒绝含隐藏文件、敏感字段或不受支持后缀的文件。本地私人打包流程与约束已通过自动化测试验证，在各网页端实机加载 `--private-overlay` 私包的效果与权限限制尚未测试，详见 [兼容性说明](compatibility.md)。

## 7. 检查是否配置成功

```sh
python3 scripts/doctor.py
```

检查本地路径、JSON 和可选配置状态，不显示密钥。此脚本不检查宿主实际联网、生图、参考图传入或视觉一致性；运行真实任务并用 /test 验收。

私人宠物档案在宿主安装后的私人目录位于 `<目标 skills 目录>/dianping-assistant/assets/pets/PET-001/`，在用于 `--private-overlay` 的独立本地目录中可放于 `pets/PET-001/`（或 `assets/pets/PET-001/`），打包后位于 ZIP 归档根目录 `dianping-assistant/assets/pets/PET-001/`（不包含公开仓库的 `skills/` 前缀，也不要放入公开仓库 `skills/dianping-assistant/` 中）；其中 `identity.jpeg` 为原始身份照，`grooming.png` 为已确认的毛发造型，两张图在生图时分别传入。

物件回归可执行 python scripts/sample_object.py "vase flowers" /tmp/object-samples --seed 21（需要 Pillow）。对下载的实物外观做目检，保留同名 JSON 和图片作为固定样本；更换查询和种子抽取其他物件。照片提供形状和材质参考，使用目标场景的光线重新成像。

### 高德短链与私有配置

配置宿主环境变量 AMAP_WEB_SERVICE_KEY，或让 DIANPING_PRIVATE_CONFIG 指向仓库以外、仅当前用户可读的 JSON 文件（同名字符串字段）。环境变量优先。跨环境安装需分别挂载私有配置。执行 `python3 skills/dianping-assistant/scripts/amap_poi.py --share 高德短链 --report` 可查看门店 ID、API 状态和手机网页入口。只有成功的 API 响应才能判断该次返回的照片数量；相册访问及图片用途仍需逐张核验。

在仅自己可访问的 ChatGPT 项目，可将 dianping-private.json 添加到项目文件，内容为一个 JSON 对象，键名 AMAP_WEB_SERVICE_KEY，值为自己的 Web 服务 Key。项目成员能够读取该文件，分享前请移除。项目内新对话从当前项目根目录运行查询脚本时会自动识别宿主挂载的文件。项目外对话需要单独配置。
