# 自动水印检查与修复（默认开启）

所有图片任务在素材选择、生成前和最终交付前自动执行。仅文字任务跳过。
1. 实际查看原图及候选图，逐个记录可见水印、日期戳、文字叠层的位置与来源；结合可用 OCR 辅助检查，不能把 OCR 无结果等同于没有水印。实体招牌、菜单、衣物图案不属于叠层。
2. 优先选画质及场景匹配的无水印授权素材。第三方署名、来源及工具自带溯源标识必须保留；来源不明的标记默认保留。不得通过裁切、遮挡或重绘绕开。
3. 对用户自有或明确授权可删除的非必要叠层，自动调用局部图像编辑工具，仅修复标记区域；不改变人物、光影、构图、真实物件及原图。私人创意成片不得主动增加非必要文字水印。
4. 当前会话可直接运行 `scripts/watermark_gate.py` 时，根据实际观察记录给出动作；编辑后重新检查，最多两次修复，仍存在残留则披露。原图保留。无脚本或无编辑工具、无可靠检测时说明降级。
5. 检查记录格式：{"inspected":true,"marks":[{"kind":"overlay","permission":"remove","region":"右下角"}]}。kind 可为 overlay、attribution、provenance、scene_text、unknown；permission 可为 remove、unknown、preserve。实际目视判断由宿主提供，脚本只负责决策，不是 OCR 或像素修复算法。

用户明确要求去掉指定成片中的水印时，按最新明确指令处理该成片，包括指明的可见来源叠字。将该标记记录为 overlay/remove。此例外优先于默认保留策略。自动目视定位，不要求用户框选；保留原始素材及来源记录。若 `scripts/local_repair.py` 及其依赖（Pillow、NumPy、SciPy）可用，执行 `scripts/local_repair.py SOURCE OUTPUT --box LEFT TOP RIGHT BOTTOM` 对 RGB 照片局部亮色水印修复；若局部修复脚本或图像依赖不可用（或背景复杂），改用宿主原生编辑工具对标记区域做局部修复，并通过 `--patch PATCH` 或原生流程输出 PNG，不得因局部修复脚本不可用而跳过下方 `scripts/watermark_gate.py` 终图交付门禁。检查局部残留、尺寸和区域外像素。

## 无水印成片的最终交付
- **通用规则（双轨必检）**：普通无水印创作须在首次生成提示中明确要求成片无叠字。禁止为测试而在正常出图指令中要求保留或添加水印。历史流程中相冲突的生成指令以本节为准。仅使用可控制展示时机的路径处理带印候选；若宿主自动公开中间候选，改用内部局部处理及最终文件交付路径。无论脚本是否可执行，均须对交付图全图与四角实际目视复检并确认干净，发现可修复残留时先修后交（最多 2 次），仍残留则披露。
- **当前会话可直接运行 `scripts/watermark_gate.py` 时**：即使前述局部修复辅助脚本（`scripts/local_repair.py`）因缺 Pillow/NumPy/SciPy 未运行，只要 `scripts/watermark_gate.py` 可运行，仍**必须**执行终图哈希门禁：记录 sha256 与 clean_regions（full、top_left、top_right、bottom_left、bottom_right，均为布尔值），运行 `scripts/watermark_gate.py --file REVIEW.json --delivery-image FINAL.png`；仅 `DELIVER` 可展示与记录哈希相同的文件。其他结果暂扣，修复后重新审核。真实招牌及菜单是场景文字。该脚本验证视觉记录和文件身份，视觉判断由宿主负责。
- **仅当 `scripts/watermark_gate.py` 本身未挂载或无法运行时（原生直出路径）**：由助手完成上述全图与四角目视检查及必要的原生修复，确认画面干净后直接交付成片，不因未跑哈希门禁而扣留图片，并简短标注 `已目视检查无水印，未运行 scripts/watermark_gate.py 哈希校验`。
