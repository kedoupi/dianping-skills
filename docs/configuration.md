# 配置与资源
所有配置均从 Agent 的进程环境读取，可在终端 export 或通过客户端的安全配置注入。 .env.example 仅是模板，不会被自动加载。
Windows PowerShell 可使用 $env:变量名 = "值"。路径建议使用绝对路径。

| 变量 | 用途 |
|---|---|
| AMAP_WEB_SERVICE_KEY | 可选：高德开放平台 Web 服务 Key，启用官方 POI 查询 |
| CHARACTER_REFERENCE_PATH | 授权成年人参考照片，本次上传优先；缺失则不生成固定身份 |
| COSTUME_DATASET_PATH | 授权服装 JSON，数组记录 id/cat/ti/zh/en/kw/t/m/i/o |
| EXPRESSION_DATASET_PATH | 授权表情 JSON，数组记录 id/cat/ti/zh/en/angles |
| COSTUME_IMAGE_BASE_TO | 服装 t/o 路径的授权图片根地址 |
| COSTUME_IMAGE_BASE_MI | 服装 m/i 路径的授权图片根地址 |
| EXPRESSION_IMAGE_BASE_OT | 表情 o/t 路径的授权图片根地址 |
| EXPRESSION_IMAGE_BASE_I | 表情 i 路径的授权图片根地址 |
| HOME_ASSET_DIR | 授权私人住宅参考图与 profile.json 的目录 |

无图库时自主搭配服装和自然表情，不编造编号；无法获得原图时使用真实描述并注明。不得自动下载未授权私人资源。原生搜索及图片工具由宿主提供，不伪造通用 API 接口。仅当宿主确实支持参考图输入才执行人物编辑。

高德 Key 在 https://lbs.amap.com/ 申请，选择 Web 服务类型，配置后可运行：
```sh
python3 skills/venue-research/scripts/amap_poi.py "门店名称" --city "城市"
```
Key 不存在时使用合法公开搜索，不打印 Key。配置后运行 python3 scripts/doctor.py，检查状态不显示密钥。

## Private resource overlay
A host that cannot inject environment variables can provision its own authorized assets/resource-config.json inside the installed skill. This is deployment configuration, not source. Keys use the same names as the table; paths are relative to the configuration file unless absolute. A dataset key may point to an authorized HTTPS JSON source. Explicit project uploads take priority. Optional local assets/portrait.webp, costumes.json and expressions.json are fallback resources. Never publish the private overlay or assets.

## 居家心情笔记（创意模式）

设置 HOME_ASSET_DIR 指向授权私人住宅资产目录，包含 profile.json 和六个房间 PNG 参考，亦可放入 dianping-note/assets/home。profile.json 保存地点、时区、虚拟房屋编号及房间文件映射；不将其或私人图片提交到仓库。环境脚本使用 Open-Meteo 并可离线返回明确未知的天气状态；室内光源参数均为模拟。参见 skills/dianping-note/references/home-diary.md。创意图片标识为非实拍。

## 查看示例

安装完毕后先执行 [快速开始](getting-started.md) 中的纯文案任务，再按需求配置授权图像资源。居家 profile.json 可包含 id、latitude、longitude、timezone、room_files 和可选 rooms（房间 windows、lamps、indirect 参数）；具体字段参见 [光照研究](home-lighting-research.md)。公开 [示例图](examples.md) 不含私人身份或住宅配置，不可视为真实消费素材。
