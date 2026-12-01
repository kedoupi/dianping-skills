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
