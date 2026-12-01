"""Keep retired rules from coming back. Passing does not prove an Agent follows the rules."""
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILLS = ("dianping-assistant", "dianping-note", "venue-research", "virtual-tryon-assistant")
SUBSTITUTES = (
    "既有降级流程", "真实描述继续", "真实数据库描述继续", "真实记录描述", "按真实记录描述", "真实描述降级",
    "失败使用描述", "时使用记录 zh/en 描述", "使用文字描述并明确", "真实文字描述继续", "仅依据描述",
    "用户明确接受", "用户接受", "同类真实场景", "同类型真实场景", "相似空间的其他", "跨店背景须", "跨店背景明确",
    "素材降级", "说明降级", "标注降级", "报告降级", "有效降级路径", "人工执行", "人工降级", "--degraded",
    "假设的漫射光", "替代来源", "替代方式", "交付真实背景并说明", "交付可用真实背景", "不可用时自然搭配",
    "Cross-venue material only", "as degraded", "可使用真实描述", "可使用真实记录描述",
)
LIGHT = ("真实场景唯一决定光影", "作为唯一环境基准", "独立创意场景才按", "真实照片始终优先", "菜品与光影",
         "原图光影优先（实景合成", "出图后实际对照原始背景", "生成后对比原图并修正", "参考照片的光影优先",
         "真实参考照片的拍摄光影优先", "门店自拍时间规则")


def documents():
    files = [ROOT / "README.md", ROOT / "README.en.md"]
    for folder in ("skills", "docs", "workflows"):
        files += sorted((ROOT / folder).rglob("*.md"))
    return {p.relative_to(ROOT).as_posix(): p.read_text(encoding="utf-8") for p in files}


class RulesTest(unittest.TestCase):
    def test_retired_rules_stay_out(self):
        for phrases in (SUBSTITUTES, LIGHT):
            found = [(name, phrase) for name, text in documents().items() for phrase in phrases if phrase in text]
            self.assertEqual(found, [])

    def test_every_skill_stops_without_a_substitute(self):
        for skill in SKILLS:
            text = (ROOT / "skills" / skill / "SKILL.md").read_text(encoding="utf-8")
            self.assertIn("查不到就直接说明查不到什么，不做任何替代，也不主动提议替代", text, skill)
            self.assertIn("宿主不支持任务脚本", text, skill)

    def test_missing_data_gets_its_own_sentence(self):
        for skill in SKILLS:
            text = (ROOT / "skills" / skill / "SKILL.md").read_text(encoding="utf-8")
            for rule in ("不管脚本能不能运行，每项都要在表格和日志之外单独写一句", "只写 empty、error 或“阻塞”不算说明",
                         "只有已经查过的才能写“查不到”", "两句不能互相代替"):
                self.assertIn(rule, text, skill)
        guide = (ROOT / "skills/dianping-assistant/references/image-task.md").read_text(encoding="utf-8")
        opening = guide.split("## 1.")[0]
        self.assertIn("宿主不支持任务脚本", opening)
        self.assertIn("查不到门店坐标：已查来源都正常返回，但没有这项数据。", opening)

    def test_review_copy_uses_the_evidence_check(self):
        base = ROOT / "skills/dianping-assistant"
        skill = (base / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn("scripts/copy_check.py", skill)
        guide = (base / "references/review-quality.md").read_text(encoding="utf-8")
        for rule in ("**不代表事实正确**", "未改写，未经程序检查", "都不能把这项检查写成“事实检查通过”或 PASS",
                     "同一段原话只能支持一个短句", "100–200 字只是参考", "**合计最多修订两轮**",
                     "不能去掉标点、把两句连起来绕过检查", "不能因此删掉用户说过的缺点",
                     "照原话的结构写成一句", "不要整段照抄原话", "不能增加、减弱或改变原来的意思",
                     "模型自己做的检查只能写“模型自查”，不能写“人工核对”", "用户说过的缺点换回用户原话", "引用检查：未通过",
                     "没有留下有依据的内容，暂不写点评正文", "程序识别不了去掉标点",
                     "没有真实体验、实拍照片或已核实的门店资料，暂不写点评正文"):
            self.assertIn(rule, guide)
        self.assertNotIn("重复检查，直到", guide)
        self.assertNotIn("无信息可支撑时简短即可", guide)
        self.assertIn("内容型笔记不受这条限制，按 dianping-note 处理", guide)
        # The choice comes before every style rule, and each conflicting rule points back to it.
        self.assertLess(guide.index("## 先选写法"), guide.index("## 1 事实记录"))
        for rule in ("正文只能逐字使用用户说的体验", "只能改标点、空格和分段", "其他体验全部保留，包括缺点",
                     "只整理原话的普通点评不执行本节", "语气不能变强或变弱", "原话没有转折、意外或强调"):
            self.assertIn(rule, guide)
        self.assertNotIn("就交付自查过的正文", guide)
        persona = (base / "references/persona.md").read_text(encoding="utf-8")
        self.assertIn("只整理原话的普通点评不使用本节语气", persona)
        self.assertIn("不能运行时只整理用户原话，不改写", skill)
        self.assertEqual([name for name, text in documents().items() if "点评依据未经程序检查" in text], [])
        daily = next(line for line in skill.splitlines() if line.startswith("默认日常："))
        for note in ("“查不到××”", "“宿主不支持任务脚本”", "“未改写，未经程序检查”", "“点评引用检查未完成，正文未改写”",
                     "“点评引用检查未通过，已删除没有依据的内容”", "暂不写点评正文的原因"):
            self.assertIn(note, daily)
        for name in SKILLS:
            text = (ROOT / "skills" / name / "SKILL.md").read_text(encoding="utf-8")
            self.assertIn("图片流程要求的 Python 脚本", text, name)
            self.assertIn("copy_check.py 无法运行时，不影响图片", text, name)
        for text in (skill, guide):
            self.assertNotIn("默认100–200字", text)
            self.assertNotIn("再自然展开", text)

    def test_no_invisible_characters(self):
        hidden = [0xa0, 0xad, 0xfeff, *range(0x200b, 0x2010), *range(0x2028, 0x202f), *range(0x2060, 0x2070),
                  *range(0x300, 0x370), *range(0xfe00, 0xfe10)]
        for folder in ("skills", "scripts", "tests", "tests_image"):
            for path in sorted((ROOT / folder).rglob("*.py")):
                found = sorted({hex(ord(x)) for x in path.read_text(encoding="utf-8") if ord(x) in hidden})
                self.assertEqual(found, [], path.name)

    def test_review_commands_include_context(self):
        for name, text in documents().items():
            for command in re.findall(r"review --file [^`。；，]*", text):
                self.assertIn("--context", command, name)

    def test_shared_files_name_their_owner(self):
        for skill in SKILLS[1:]:
            text = (ROOT / "skills" / skill / "SKILL.md").read_text(encoding="utf-8")
            self.assertNotIn("运行共享 scripts/scene_review.py", text, skill)

    def test_venue_images_use_the_task_script(self):
        base = ROOT / "skills/dianping-assistant"
        self.assertIn("references/image-task.md", (base / "SKILL.md").read_text(encoding="utf-8"))
        guide = (base / "references/image-task.md").read_text(encoding="utf-8")
        for command in ("plan", "resume", "prompt", "review --image", "review --checks", "review --lost", "deliver", "status"):
            self.assertIn(command, guide)

    def test_commands_do_not_depend_on_the_current_folder(self):
        for name, text in documents().items():
            if name.startswith("skills/"):
                for command in re.findall(r"\b(?:python3?|py -3) +(\S*\.py\b)", text):
                    self.assertTrue(command.startswith('"SKILL_DIR/scripts/'), (name, command))
        for skill in SKILLS:
            text = (ROOT / "skills" / skill / "SKILL.md").read_text(encoding="utf-8")
            self.assertIn("SKILL_DIR 换成脚本所属 Skill 目录", text, skill)
            self.assertIn("不写入 Skill 目录", text, skill)

    def test_scripts_run_from_another_folder(self):
        with tempfile.TemporaryDirectory() as tmp:
            installed, work = Path(tmp) / "有 空格" / "skills", Path(tmp) / "work"
            shutil.copytree(ROOT / "skills", installed, ignore=shutil.ignore_patterns("__pycache__"))
            work.mkdir()
            env = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1"}
            for script in sorted(installed.glob("*/scripts/*.py")):
                if script.name == "local_repair.py":
                    continue    # Needs Pillow; its tests run in the image-repair job.
                done = subprocess.run([sys.executable, str(script), "--help"], cwd=work, env=env, capture_output=True)
                self.assertEqual(done.returncode, 0, (script.name, done.stderr))
            (work / "intake.json").write_text(
                '{"entry": "text", "operation": "text", "place": "none", "light_request": "default"}', encoding="utf-8")
            task = installed / "dianping-assistant/scripts/image_task.py"
            done = subprocess.run([sys.executable, str(task), "plan", "--task", str(work / "task.json"),
                                   "--intake", str(work / "intake.json")], cwd=tmp, env=env, capture_output=True)
            self.assertEqual(done.returncode, 0, done.stdout)
            self.assertTrue((work / "task.json").is_file())


if __name__ == "__main__":
    unittest.main()
