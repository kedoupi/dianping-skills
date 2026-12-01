import datetime as dt
import sys
import tempfile
import unittest
from pathlib import Path
from zoneinfo import ZoneInfo
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skills/dianping-note/scripts"))
import home_lighting as lighting
import home_workflow as workflow


class WorkflowTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.file = Path(self.tmp.name) / "sample"
        self.file.write_bytes(b"example")
    def task(self, hour=10, weather=None, curtain="sheer", lamps=()):
        c = lighting.context(dt.datetime(2026,11,30,hour,tzinfo=ZoneInfo("Asia/Shanghai")),
            39.8,116.5,"living",curtain,lamps,False,
            weather or {"status":"model_data","cloud_cover":0,"direct_normal_irradiance":500})
        return workflow.prepare(c,self.file,self.file,self.file)
    def checks(self, stage):
        return dict.fromkeys(workflow.ENV_CHECKS if stage=="environment" else workflow.FINAL_CHECKS,True)
    def test_cache_day_night(self):
        day, night = self.task(), self.task(21,curtain="blackout",lamps=("floor",))
        workflow.review(night,"environment",self.file,self.checks("environment"))
        with self.assertRaises(ValueError):
            workflow.review(day,"environment",self.file,self.checks("environment"),cache=night["environment_review"])
    def test_cache_weather_and_time(self):
        base=self.task()
        for other in (self.task(11), self.task(weather={"status":"model_data","cloud_cover":99}), self.task(curtain="open")):
            self.assertNotEqual(base["key"],other["key"])
    def test_cache_exact(self):
        a,b=self.task(),self.task()
        workflow.review(a,"environment",self.file,self.checks("environment"))
        workflow.review(b,"environment",self.file,self.checks("environment"),cache=a["environment_review"])
        self.assertEqual(b["stage"],"portrait")
    def test_weather_unknown(self):
        with self.assertRaises(ValueError): self.task(weather={"status":"unavailable"})
        for status in ("unavailable", "not_found", "supplied_data_unverified"):
            with self.assertRaises(workflow.WeatherMissing): self.task(weather={"status":status})
    def test_degraded_flag_removed(self):
        import subprocess
        result=subprocess.run([sys.executable,workflow.__file__,"prepare","--degraded"],capture_output=True)
        self.assertEqual(result.returncode,2)
    def test_stage_and_review(self):
        x=self.task()
        with self.assertRaises(ValueError): workflow.prompt(x,"portrait")
        with self.assertRaises(ValueError): workflow.review(x,"environment",self.file,{"layout":True})
        workflow.review(x,"environment",self.file,self.checks("environment"))
        self.assertIn("approved environment",workflow.prompt(x,"portrait",self.file))
        workflow.review(x,"portrait",self.file,self.checks("portrait"))
        self.assertEqual(x["stage"],"complete")
    def test_retry_limit(self):
        x=self.task()
        for _ in range(3):
            workflow.review(x,"environment",self.file,dict.fromkeys(workflow.ENV_CHECKS,False))
        self.assertEqual(x["stage"],"failed")

    def test_window_drift_blocks_both_stages(self):
        task = self.task()
        for stage in ("environment", "portrait"):
            self.assertIn(str(self.file.resolve()), workflow.prompt(task, stage, self.file))
            checks = self.checks(stage)
            checks["window_view"] = False
            workflow.review(task, stage, self.file, checks)
            self.assertEqual(task["stage"], stage)
            workflow.review(task, stage, self.file, self.checks(stage))

    def test_changed_window_reference_is_rejected(self):
        task = self.task()
        self.file.write_bytes(b"different room")
        with self.assertRaises(ValueError):
            workflow.prompt(task, "environment")

    def test_old_window_unchecked_task_requires_new_review(self):
        task = self.task()
        task["version"] = 4
        with self.assertRaises(ValueError):
            workflow.review(task, "environment", self.file, self.checks("environment"))
