# 自动水印检查与修复（默认开启）

所有图片任务在素材选择、生成前和最终交付前自动执行。仅文字任务跳过。
1. 实际查看原图及候选图，逐个记录可见水印、日期戳、文字叠层的位置与来源；结合可用 OCR 辅助检查，不能把 OCR 无结果等同于没有水印。实体招牌、菜单、衣物图案不属于叠层。
2. 优先选画质及场景匹配的无水印授权素材。第三方署名、来源及工具自带溯源标识必须保留；来源不明的标记默认保留。不得通过裁切、遮挡或重绘绕开。
3. 对用户自有或明确授权可删除的非必要叠层，自动调用局部图像编辑工具，仅修复标记区域；不改变人物、光影、构图、真实物件及原图。私人创意成片不得主动增加非必要文字水印。
4. 使用 scripts/watermark_gate.py 根据实际观察记录给出动作；编辑后重新检查，最多两次修复，仍存在残留则披露。原图保留。无编辑工具或无可靠检测时，说明宿主不支持并停下相应步骤。
5. 检查记录格式：{"inspected":true,"marks":[{"kind":"overlay","permission":"remove","region":"右下角"}]}。kind 可为 overlay、attribution、provenance、scene_text、unknown；permission 可为 remove、unknown、preserve。实际目视判断由宿主提供，脚本只负责决策，不是 OCR 或像素修复算法。

用户明确要求去掉指定成片中的水印时，按最新明确指令处理该成片，包括指明的可见来源叠字。将该标记记录为 overlay/remove。此例外优先于默认保留策略。自动目视定位，不要求用户框选；保留原始素材及来源记录。使用 scripts/local_repair.py SOURCE OUTPUT --box LEFT TOP RIGHT BOTTOM 对 RGB 照片局部亮色水印执行修复（Pillow、NumPy、SciPy）。复杂背景可对裁出的局部图使用宿主编辑工具，再通过 --patch PATCH 无损拼回原图。检查局部残留、尺寸和区域外像素，输出 PNG。OUTPUT 必须是新文件，已存在时脚本拒绝写入；重试请换文件名。

## 无水印成片的最终交付
普通无水印创作须在首次生成提示中明确要求成片无叠字。禁止为测试而在正常出图指令中要求保留或添加水印。历史流程中相冲突的生成指令以本节为准。仅使用可控制展示时机的路径处理带印候选；若宿主自动公开中间候选，改用内部局部处理及最终文件交付路径。
完成编辑后，对交付文件全图和四角实际目视，检查可读或残留的标记与修补质量，记录 sha256 与 clean_regions（full、top_left、top_right、bottom_left、bottom_right，均为布尔值）。运行 watermark_gate.py --file REVIEW.json --delivery-image FINAL.png；仅 DELIVER 可展示与记录哈希相同的文件。其他结果暂扣，修复后重新审核。真实招牌及菜单是场景文字。按规则必须保留的第三方署名、来源或工具溯源标识，记录为 attribution 或 provenance，permission 写 preserve，可以交付；来源不明或未去除的叠层仍暂扣。clean_regions 为 true，表示该区域除场景文字和上述已登记标识外，没有其他标记或修补残留。该脚本验证视觉记录和文件身份，视觉判断由宿主负责。
