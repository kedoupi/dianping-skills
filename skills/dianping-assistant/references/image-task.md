# 图片任务脚本（首版）

用于 /review 的私人人物图和真实门店的 /photo。每张图一个任务文件，放在本次任务的私有目录，不放进 Skill 或公开仓库。流程、光照、机位、必检项和次数都以脚本输出为准；模型只负责理解需求、查找资料、生图和看图。脚本无法运行时，显示“宿主不支持任务脚本”，停止图片任务，文案照常；还要看已有的查询记录，每项缺失的必需资料都按 SKILL.md 另写一句“查不到××”，例如“查不到门店坐标：已查来源都正常返回，但没有这项数据。已查：高德；商家官网。”不要为此再去查其他资料。

## 1. 填写 intake.json

只能使用下列值。无法归类就先弄清需求，不要猜；脚本会拒绝未知字段和取值。

| 字段 | 取值 |
|---|---|
| entry / operation / place | `review` 或 `photo` / `portrait` / `venue` |
| light_request | 默认 `default`；用户要求改时间用 `new_time`；明确要求沿用原照片光线用 `keep_source` |
| venue_id | 已核实的本店 ID。首版不支持其他门店背景，用户指定也要说明不支持 |
| setting | `indoor` 或 `outdoor`。用户要求室内就填 indoor；没有要求时，按目视确认的本店照片填写，可以用门头 |
| time_source、time | 用户说了到店时间填 `specified` 和具体时间（必须有日期和小时），例如“今天中午去的”填当天 `2026-12-01T12:00`；没说填 `now`，不填 time。不从照片或 EXIF 猜 |
| lamp_basis | 要靠营业时间判断灯光时填 `opening_hours`；否则填 `creative_assumption`，交付时会注明灯具开关是创作设定。查不到营业时间后不能改成后者 |
| scene | `entrance`、`table`、`cafe`、`other` |
| mood、activity、camera、limited_space | 可选。mood：`neutral`/`low`/`happy`；activity：`none`/`hands_busy`；camera：`auto`/`selfie`/`friend`；limited_space：true/false |
| requested_assets | 用户本次指定或要求使用的 `outfit`、`expression` 图片；填写后不再使用对应的库。lookups 中写了的图片也一定会作为必需素材 |
| assets | 人物参考 `identity`、服装库 `outfit_dataset`、表情库 `expression_dataset`。本次指定的文件写 `explicit`，项目指定的写 `project`；都没有就不写，脚本会继续查配置 |
| skill_dirs | 需要一起查找资源的其他 Skill 目录，必须明确填写；目录不存在或没有 SKILL.md 会报错 |
| observation | 仅 keep_source 使用：实际看到的原图光线。此时不填时间和 lamp_basis；用户要求室内或室外时仍要填 setting，程序会核对照片 |

`lookups` 记录已经完成的查询。门店任务需要 `coordinates`、`timezone` 和 `scene`；keep_source 只需要 `scene`；选择 opening_hours 时还需要 `opening_hours`。用户要求使用的服装或表情图必须查询；只要设置了服装库或表情库，对应图片也必须查询。人物参考和两个库由脚本自己查询，不能代填。天气也由脚本查询；只有返回 `weather_request` 时，才能按第 3 节代取。

```json
{
  "entry": "review", "operation": "portrait", "place": "venue", "light_request": "default",
  "venue_id": "POI-1", "setting": "indoor", "time_source": "now",
  "lamp_basis": "creative_assumption", "scene": "table",
  "assets": {"identity": {"explicit": "/private/me.png"}},
  "lookups": {
    "coordinates": {"subject_id": "POI-1", "value": {"latitude": 39.9, "longitude": 116.4},
                    "attempts": [{"source": "高德", "result": "found"}]},
    "timezone": {"subject_id": "POI-1", "value": "Asia/Shanghai",
                 "attempts": [{"source": "高德", "result": "found"}]},
    "scene": {"subject_id": "POI-1", "setting": "indoor", "value": "/private/scene.jpg",
              "attempts": [{"source": "高德", "result": "empty"}, {"source": "商家相册", "result": "found"}]}
  }
}
```

- 每次查询都要如实记录：`found` 是查到了；`empty` 是来源正常返回但没有；`error` 是没查成，必须写 `reason`，例如没有配置 Key、无权限或网络失败。没查过不能写成 empty。每个来源最多记 2 次。
- 门店资料的 `subject_id` 必须是本店 ID。要求室内却只找到门头，这次查询记为 empty。
- 高德返回的坐标是“经度,纬度”，填写时注意顺序。
- 场景、服装和表情图支持 PNG、JPEG、WebP，其他格式先转换同一张图。文件不存在、损坏或无法读取时返回 3；重新找到同一项素材后用 resume。
- 首版不能附带宠物参考图。用户指定自家宠物出镜时，说明暂不支持并停下这张图。
- 仅文案可以直接写，不必建任务。

## 2. 按顺序运行

SKILL_DIR 换成 dianping-assistant 目录的完整路径，命令中的文件名换成私有任务目录里的完整路径。没有 python3 命令时，可用 python 或 py -3（Python 3.9+）。

```sh
python3 "SKILL_DIR/scripts/image_task.py" plan    --task task.json --intake intake.json
python3 "SKILL_DIR/scripts/image_task.py" prompt  --task task.json
python3 "SKILL_DIR/scripts/image_task.py" review --image candidate.png --task task.json
python3 "SKILL_DIR/scripts/image_task.py" review --checks checks.json  --task task.json
python3 "SKILL_DIR/scripts/image_task.py" deliver --task task.json --image candidate.png --watermark watermark.json
```

1. `plan`：检查需求和数据。返回 3 时，原样显示 `messages`，停下图片。不要改 intake、换模式或新建任务来绕过。
2. `resume --task task.json --lookups more.json`：只在对同一项数据做了新的查找后使用，more.json 只写这些查询；只需重查天气或脚本查询的素材时，不加 `--lookups`。只有返回 `weather_request` 时，才可以按第 3 节代取天气。两种方式合计最多 2 次，模式、时间和已查到的数据不会改变。
3. `prompt`：按 `attach` 的顺序附上全部图片，并传入完整提示。可以补充构图和情绪，但不能改动其中的光照、机位和参考图职责。
4. `review --image`：登记生图结果，得到检查模板。实际看图后，把每个 null 改成 true 或 false；只有 `not_applicable_allowed` 中的项目可以填 `"not_applicable"`。有问题时，`recovery` 填 `repair`（局部修复）或 `regenerate`（整体重做）。有多个主体或手持物品时，提交前先运行 scene_review.py，未通过的问题记到对应检查项（例如 anatomy、shadows）。再用 `review --checks` 提交，并按返回的下一步继续。
5. `review --lost --task task.json`：已登记的图片或待修复的底图丢失、被改动时使用。已经发出过修复提示词时，先确认宿主没有生成结果。已用次数不退回，程序会给出下一步。
6. `deliver`：水印记录的格式见 watermark.md。去水印后的新文件要重新登记和检查；没通过时，`repair` 会回到去水印前已通过的图，可以再去一次水印或交付原图，`regenerate` 会整体重做。次数用完后，只有次要问题的图也可以去水印，但新文件同样要检查。只有 `DELIVER` 或 `QUALITY_UNRESOLVED` 可以展示；后者要同时说明 `unresolved` 中的问题。两种情况都必须附上 `disclosure`。`HOLD` 不得展示；次数用完且关键检查没通过时不交付。
7. `status --task task.json`：查看进度和下一步。中断后先运行它；已经发出过提示词时，先查宿主有没有生成结果，避免重复生图。

返回码：0 可以继续；1 需要修复、次数用完或暂扣；2 输入或步骤有误；3 缺少必需数据。

## 3. 代取天气（Python 连不上网时）

只有脚本每次都连不上 Open-Meteo 时，才会返回 `weather_request`。只要脚本收到过 Open-Meteo 的任何错误、残缺或空数据，或宿主取回的是 Open-Meteo 错误或空数据，这个任务就不再允许代取，任务文件会记住；不要自己拼地址或新建任务绕过。

1. 用宿主自带的联网工具原样打开 `weather_request`，不改参数。这会把门店坐标发给 Open-Meteo，宿主的联网服务也会看到。
2. 把返回的**原始 JSON** 原样存成文件，不摘要、不改写、不补数值，也不用其他天气来源。工具只能给出摘要或不能保存原文时，就算没取到。
3. 运行 `resume --task task.json --weather weather.json`。脚本会核对位置、时区、日期、单位、全天 24 小时的数据范围和日出日落格式；不合格就继续停下。只有文件无法识别（例如保存时被截断）或与任务不符、次数也没用完时，才会再次给出 `weather_request`；宿主收到 Open-Meteo 错误时，也把返回的 JSON 存下来提交，让任务记住。`--weather` 和 `--lookups` 不能同时使用。

没取到就原样显示 `messages`，停下图片。返回的位置是附近的天气网格点，脚本只要求相距不超过 30 公里，分不出同城的不同门店，也无法证明文件没有被改过。因此必须使用当前任务给出的地址。Python 不支持 SOCKS 代理：这种代理的回应可能被当成 Open-Meteo 的回应，任务会停下且不允许代取；需先改用 HTTP 代理或直连。

## 4. 补图和修改

用新的任务文件运行 `plan`，并加上 `--parent 原任务.json --action add` 或 `revise`。intake 只写要改的字段：

- `add` 可以改 scene、mood、activity、camera、limited_space、setting、requested_assets 和对应的 lookups。换服装或表情图时，同时写 requested_assets；沿用原光照时换场景图，必须同时更新 observation。
- `revise` 写 `{}`，以已通过检查的原图为基础；用户要改的具体内容补充到提示词里。不能更换参考图，换服装、表情用 add；也不能修改以 `QUALITY_UNRESOLVED` 交付的图，需要新建任务。

两者都沿用原来的模式、门店、时刻和天气。用户要求换时间或模式时，新建任务。

## 5. 脚本管不到的地方

脚本不能强制宿主调用它，也不能核实查询记录、代取的天气文件和看图结果是否真实。素材检查只确认文件格式和基本结构，不是完整解码，仍要实际打开查看。不得为了通过检查预填 true。
