import contextlib
import io
import itertools
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skills/dianping-assistant/scripts"))
import environment_engine as engine
import image_task as t

PNG = (b"\x89PNG\r\n\x1a\n" + b"\x00\x00\x00\x07tEXtfixture\x00\x00\x00\x00"
       + b"\x00\x00\x00\x00IEND\xaeB`\x82")
GOOD = {"status": "model_data", "source": "Open-Meteo", "direct_normal_irradiance": 0}


class ImageTaskTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name)
        self.task = self.dir / "task.json"
        self.scene, self.person = self.image("scene"), self.asset("person.png")
        self.skill = self.dir / "skill"
        for target in (mock.patch.object(t.resource_resolver, "SKILL", self.skill),
                       mock.patch.dict(os.environ, {k: "" for k in t.resource_resolver.RESOURCES})):
            target.start()
            self.addCleanup(target.stop)
        patcher = mock.patch.object(engine, "weather", return_value=dict(GOOD))
        self.weather = patcher.start()
        self.addCleanup(patcher.stop)

    def image(self, name, data=None):
        path = self.dir / name
        path.write_bytes(PNG + (data or name).encode())
        return str(path)

    def asset(self, name, data=PNG):
        path = self.dir / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        return str(path)

    def write(self, name, data):
        path = self.dir / name
        path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        return str(path)

    def cli(self, command, *args, task=None):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = t.main([command, "--task", str(task or self.task), *args])
        return code, json.loads(out.getvalue())

    def found(self, value, subject="V1", source="amap"):
        return {"subject_id": subject, "value": value, "attempts": [{"source": source, "result": "found"}]}

    def miss(self, *results):
        return {"attempts": [{"source": f"s{i}", "result": r, "reason": "timeout" if r == "error" else ""}
                             for i, r in enumerate(results)]}

    def venue(self, **changes):
        intake = {"entry": "review", "operation": "portrait", "place": "venue", "light_request": "default",
                  "setting": "outdoor", "time_source": "specified", "time": "2026-11-30T23:20",
                  "scene": "entrance", "venue_id": "V1", "lamp_basis": "creative_assumption",
                  "assets": {"identity": {"explicit": self.person}},
                  "lookups": {"coordinates": self.found({"latitude": 39.8, "longitude": 116.5}),
                              "timezone": self.found("Asia/Shanghai"),
                              "scene": {**self.found(self.scene), "setting": "outdoor"}}}
        lookups = changes.pop("lookups", {})
        intake.update(changes)
        intake["lookups"].update(lookups)
        return intake

    def source(self, **changes):
        return {"entry": "photo", "operation": "portrait", "place": "venue", "light_request": "keep_source",
                "observation": "noon window light from left", "venue_id": "V1",
                "assets": {"identity": {"explicit": self.person}},
                "lookups": {"scene": self.found(self.scene, source="user")}, **changes}

    def direct(self, intake):
        return t.plan(intake, self.dir / "direct.assets")

    def plan(self, intake, **kw):
        return self.cli("plan", "--intake", self.write("intake.json", intake), **kw)

    def candidate(self, name, fail=(), recovery=None, task=None, **edits):
        code, out = self.cli("review", "--image", self.image(name), task=task)
        self.assertEqual(code, 0, out)
        record = out["template"]
        record["checks"] = {k: k not in fail for k in record["checks"]}
        record["checks"].update(edits)
        record["recovery"] = recovery
        return record

    def submit(self, record, task=None):
        return self.cli("review", "--checks", self.write("checks.json", record), task=task)

    def deliver(self, name, **kw):
        path = self.dir / name
        mark = {"inspected": True, "marks": [], "sha256": t.digest(path),
                "clean_regions": dict.fromkeys(t.watermark_gate.REGIONS, True)}
        return self.cli("deliver", "--image", str(path), "--watermark", self.write("mark.json", mark), **kw)

    # ---- complete flows
    def test_venue_flow(self):
        code, out = self.plan(self.venue())
        self.assertEqual((code, out["stage"], out["light"]), (0, "planned", "venue"))
        prompt = self.cli("prompt")[1]["prompt"]
        self.assertIn("Relight", prompt)
        self.assertIn("never lighting", prompt)
        self.assertIn('"mode": "selfie"', prompt)
        record = self.candidate("one")
        self.assertEqual(set(record["checks"]), set(engine.CHECKS + engine.VENUE_CHECKS + t.PERSON))
        record["checks"]["solar_shadows"] = "not_applicable"
        self.assertEqual(self.submit(record)[1]["verdict"], "PASS")
        code, out = self.deliver("one")
        self.assertEqual((code, out["verdict"], out["public_evidence"]), (0, "DELIVER", False))

    def test_source_flow_never_queries_weather(self):
        self.assertEqual(self.plan(self.source())[1]["light"], "source")
        prompt = self.cli("prompt")[1]["prompt"]
        self.assertIn("Never relight", prompt)
        self.assertNotIn("Camera:", prompt)
        self.assertEqual(self.submit(self.candidate("one"))[0], 0)
        self.assertIn("非真实到店照片", self.deliver("one")[1]["disclosure"])
        self.weather.assert_not_called()

    # ---- lookup failures
    def blocked(self, intake, field, state):
        code, out = self.plan(intake)
        self.assertEqual((code, out["verdict"], out["stage"]), (3, "BLOCKED", "blocked"), out)
        self.assertEqual([(f["field"], f["status"]) for f in out["failures"]], [(field, state)])
        self.assertIn("查不到", out["messages"][0])
        self.assertEqual((out["stopped"], out["unaffected"]), (["image"], ["text"]))
        self.assertIsNone(json.loads(self.task.read_text(encoding="utf-8"))["context"])
        for step in (["prompt"], ["review", "--image", self.scene]):
            self.assertEqual(self.cli(*step)[0], 2)
        return out

    def test_missing_coordinates_block_before_weather(self):
        self.blocked(self.venue(lookups={"coordinates": self.miss("empty", "empty")}), "coordinates", "not_found")
        self.weather.assert_not_called()

    def test_any_error_means_unknown_not_absent(self):
        out = self.blocked(self.venue(lookups={"coordinates": self.miss("empty", "error")}),
                           "coordinates", "unavailable")
        self.assertIn("无法确认", out["messages"][0])
        self.assertIn("timeout", out["messages"][0])

    def test_weather_failure_and_empty_are_different(self):
        self.weather.return_value = {"status": "unavailable", "source": "Open-Meteo", "reason": "URLError"}
        self.blocked(self.venue(), "weather", "unavailable")
        self.task.unlink()
        self.weather.return_value = {"status": "not_found", "source": "Open-Meteo", "reason": "no sample"}
        self.blocked(self.venue(), "weather", "not_found")

    def test_requested_asset_blocks_but_unrequested_does_not(self):
        self.blocked(self.venue(requested_assets=["outfit"], lookups={"outfit": self.miss("error")}),
                     "outfit", "unavailable")
        self.task.unlink()
        self.assertEqual(self.plan(self.venue())[0], 0)

    def test_missing_scene_or_identity_blocks(self):
        self.blocked(self.venue(lookups={"scene": self.miss("empty")}), "scene", "not_found")
        self.task.unlink()
        self.blocked(self.venue(assets={}), "identity", "not_found")
        self.task.unlink()
        self.asset("skill/assets/portrait.webp")
        for path, status in ((str(self.dir / "absent.png"), "not_found"), (self.asset("bad.png", b"x"), "unavailable")):
            out = self.blocked(self.venue(assets={"identity": {"explicit": path}}), "identity", status)
            self.assertNotIn(str(self.dir), out["messages"][0])
            self.task.unlink()

    def test_host_cannot_declare_identity(self):
        intake = self.venue(assets={}, lookups={"identity": self.found(self.person, "me", "user")})
        self.assertEqual(self.plan(intake)[0], 2)

    def test_configured_dataset_makes_its_image_required(self):
        for dataset, role in (("outfit_dataset", "outfit"), ("expression_dataset", "expression")):
            assets = {"identity": {"explicit": self.person}}
            good = self.asset("data.json", b'[{"id": "a"}]')
            assets[dataset] = {"project": good}
            self.assertEqual(self.plan(self.venue(assets=assets))[0], 2)
            self.assertFalse(self.task.exists())
            self.blocked(self.venue(assets=assets, lookups={role: self.miss("error")}), role, "unavailable")
            self.task.unlink()
            found = {role: self.found(self.image("picked"), "record-a")}
            self.assertEqual(self.plan(self.venue(assets=assets, lookups=found))[0], 0)
            self.task.unlink()
            self.asset("data.json", b"broken")
            self.blocked(self.venue(assets=assets), dataset, "unavailable")
            self.task.unlink()
            # The user's own picture for this task has priority; the broken dataset is never used.
            self.assertEqual(self.plan(self.venue(assets=assets, requested_assets=[role], lookups=found))[0], 0)
            self.task.unlink()

    def test_repaired_dataset_can_resume_with_its_image(self):
        path = self.asset("data.json", b"broken")
        assets = {"identity": {"explicit": self.person}, "outfit_dataset": {"project": path}}
        self.blocked(self.venue(assets=assets), "outfit_dataset", "unavailable")
        self.asset("data.json", b'[{"id": "a"}]')
        self.assertEqual(self.cli("resume")[0], 2)
        more = self.write("more.json", {"outfit": self.found(self.image("picked"), "record-a")})
        self.assertEqual(self.cli("resume", "--lookups", more)[0], 0)

    def test_found_identity_is_not_searched_again(self):
        self.blocked(self.venue(lookups={"coordinates": self.miss("error")}), "coordinates", "unavailable")
        Path(self.person).unlink()
        more = self.write("more.json", {"coordinates": self.found({"latitude": 39.8, "longitude": 116.5}, source="site")})
        self.assertEqual(self.cli("resume", "--lookups", more)[0], 0)

    def test_indoor_request_never_accepts_an_entrance_photo(self):
        indoor = {"setting": "indoor", "scene": "table"}
        self.assertEqual(self.plan(self.venue(**indoor))[0], 2)
        self.assertEqual(self.plan(self.venue(setting="indoor"))[0], 2)
        untagged = self.venue(lookups={"scene": self.found(self.scene)})
        self.assertEqual(self.plan(untagged)[0], 2)
        self.assertFalse(self.task.exists())
        self.blocked(self.venue(**indoor, lookups={"scene": self.miss("empty")}), "scene", "not_found")
        self.task.unlink()
        tagged = {**self.found(self.scene), "setting": "indoor"}
        self.assertEqual(self.plan(self.venue(setting="indoor", lookups={"scene": tagged}))[0], 2)
        self.assertEqual(self.plan(self.venue(**indoor, lookups={"scene": tagged}))[0], 0)

    def test_opening_hours(self):
        hours = {"lamp_basis": "opening_hours"}
        self.assertEqual(self.plan(self.venue(**hours))[0], 2)
        self.blocked(self.venue(**hours, lookups={"opening_hours": self.miss("empty")}), "opening_hours", "not_found")
        self.task.unlink()
        self.assertEqual(self.plan(self.venue(lamp_basis=None))[0], 2)
        wrong = self.found("10:00-22:00", "V2")
        self.assertEqual(self.plan(self.venue(**hours, lookups={"opening_hours": wrong}))[0], 2)
        self.assertEqual(self.plan(self.venue(**hours, lookups={"opening_hours": self.found("10:00-22:00")}))[0], 0)
        self.assertIn("10:00-22:00", self.cli("prompt")[1]["prompt"])
        self.task.unlink()
        self.plan(self.venue())
        self.assertIn("creative assumption", self.cli("prompt")[1]["prompt"])
        self.submit(self.candidate("one"))
        self.assertIn("灯具开关为创作设定", self.deliver("one")[1]["disclosure"])

    def test_other_venue_background_is_unsupported(self):
        for intake in (self.venue(lookups={"scene": {**self.found(self.scene, "V2"), "setting": "outdoor"}}),
                       self.source(lookups={"scene": self.found(self.scene, "V2")})):
            code, out = self.plan(intake)
            self.assertEqual(code, 2)
            self.assertIn("不支持", out["message"])
        no_venue = self.source()
        del no_venue["venue_id"]
        self.assertEqual(self.plan(no_venue)[0], 2)

    def test_not_searched_wrong_venue_and_declared_status_are_errors(self):
        unsearched = self.venue()
        del unsearched["lookups"]["coordinates"]
        for intake in (unsearched,
                       self.venue(lookups={"timezone": self.found("Asia/Shanghai", "V2")}),
                       self.venue(lookups={"coordinates": {"status": "not_found", "attempts": []}}),
                       self.venue(lookups={"coordinates": {"attempts": [{"source": "s", "result": "error"}]}}),
                       self.venue(lookups={"coordinates": {"attempts": [{"source": "s", "result": "empty"}] * 3}}),
                       self.venue(lookups={"coordinates": self.found({"latitude": 116.5, "longitude": 39.8})})):
            self.assertEqual(self.plan(intake)[0], 2)
            self.assertFalse(self.task.exists())

    def test_text_is_unaffected(self):
        code, out = self.plan({"entry": "review", "operation": "text", "place": "none", "light_request": "default",
                               "lookups": {"coordinates": self.miss("error")}})
        self.assertEqual((code, out["stage"], out["failures"][0]["status"]), (0, "text_ready", "unavailable"))
        self.weather.assert_not_called()

    def test_resume_keeps_mode_time_and_found_data(self):
        self.blocked(self.venue(time_source="now", time=None, lookups={"coordinates": self.miss("error")}),
                     "coordinates", "unavailable")
        before = json.loads(self.task.read_text(encoding="utf-8"))
        bad = self.write("bad.json", {"scene": self.found(self.scene)})
        self.assertEqual(self.cli("resume", "--lookups", bad)[0], 2)
        more = self.write("more.json", {"coordinates": self.found({"latitude": 39.8, "longitude": 116.5}, source="site")})
        self.assertEqual(self.cli("resume", "--lookups", more)[0], 0)
        after = json.loads(self.task.read_text(encoding="utf-8"))
        self.assertEqual(before["policy"], after["policy"])
        stamp = t.dt.datetime.fromisoformat
        self.assertEqual(stamp(before["requested_at"]), stamp(after["context"]["timestamp"]))
        self.assertEqual(len(after["intake"]["lookups"]["coordinates"]["attempts"]), 2)

    def raw_weather(self, **changes):
        hours = [f"2026-11-30T{h:02d}:00" for h in range(24)]
        data = {"latitude": 39.8, "longitude": 116.5, "timezone": "Asia/Shanghai",
                "hourly_units": dict(engine.UNITS),
                "hourly": {"time": hours, **{f: [0] * 24 for f in engine.FIELDS}},
                "daily": {"time": ["2026-11-30"], "sunrise": ["2026-11-30T07:15"], "sunset": ["2026-11-30T16:50"]}}
        return self.write("raw.json", {**data, **changes})

    def unreachable(self):
        self.weather.return_value = {"status": "unavailable", "source": "Open-Meteo", "reason": "URLError",
                                     "unreachable": True}
        return self.blocked(self.venue(), "weather", "unavailable")

    def test_host_fetches_weather_only_when_unreachable(self):
        out = self.unreachable()
        self.assertIn("latitude=39.8&longitude=116.5", out["weather_request"])
        self.assertIn("2026-11-30", out["weather_request"])
        self.assertEqual(self.cli("status")[1]["weather_request"], out["weather_request"])
        self.assertEqual(self.cli("resume", "--weather", str(self.dir / "none.json"))[0], 2)
        self.assertEqual(self.cli("status")[1]["resumes_left"], 2)
        self.weather.reset_mock()
        code, out = self.cli("resume", "--weather", self.raw_weather())
        self.assertEqual((code, out["stage"]), (0, "planned"), out)
        self.assertNotIn("weather_request", out)
        self.weather.assert_not_called()
        saved = json.loads(self.task.read_text(encoding="utf-8"))
        self.assertEqual(saved["context"]["weather"]["retrieved_by"], "host")
        self.assertEqual(self.cli("prompt")[0], 0)

    def test_bad_host_weather_uses_the_retry_limit(self):
        self.unreachable()
        bad = self.raw_weather(timezone="Asia/Tokyo")
        code, out = self.cli("resume", "--weather", bad)
        self.assertEqual((code, out["resumes_left"], out["failures"][0]["status"]), (3, 1, "unavailable"))
        self.assertIn("different timezone", out["messages"][0])
        self.assertIn("weather_request", out)
        code, out = self.cli("resume", "--weather", bad)
        self.assertEqual((code, out["resumes_left"]), (3, 0))
        self.assertNotIn("weather_request", out)
        self.assertEqual(self.cli("resume", "--weather", self.raw_weather())[0], 2)

    def test_host_weather_is_refused_after_an_answer(self):
        down = {"status": "unavailable", "source": "Open-Meteo", "reason": "URLError", "unreachable": True}
        for status, reason in (("not_found", "no sample"), ("unavailable", "HTTPError")):
            with self.subTest(status=status):
                self.weather.return_value = {"status": status, "source": "Open-Meteo", "reason": reason}
                self.assertNotIn("weather_request", self.blocked(self.venue(), "weather", status))
                self.assertEqual(self.cli("resume", "--weather", self.raw_weather())[0], 2)
                # A later lost connection must not reopen it.
                self.weather.return_value = dict(down)
                self.assertNotIn("weather_request", self.cli("resume")[1])
                self.assertEqual(self.cli("resume", "--weather", self.raw_weather())[0], 2)
                self.task.unlink()

    def test_host_answer_closes_the_request(self):
        empty = {"hourly": {"time": [f"2026-11-30T{h:02d}:00" for h in range(24)],
                            **{f: [None] * 24 for f in engine.FIELDS}}}
        for changes, status in ((empty, "not_found"), ({"error": True, "reason": "limit"}, "unavailable")):
            with self.subTest(status=status):
                self.unreachable()
                code, out = self.cli("resume", "--weather", self.raw_weather(**changes))
                self.assertEqual((code, out["failures"][0]["status"], out["resumes_left"]), (3, status, 1))
                self.assertNotIn("weather_request", out)
                self.assertEqual(self.cli("resume", "--weather", self.raw_weather())[0], 2)
                self.assertNotIn("weather_request", self.cli("resume")[1])
                self.task.unlink()

    def test_host_weather_is_not_offered_while_other_data_is_missing(self):
        self.unreachable()
        Path(self.scene).unlink()
        out = self.cli("resume")[1]
        self.assertEqual([f["field"] for f in out["failures"]], ["scene"])
        self.assertNotIn("weather_request", out)

    def test_hostile_weather_file_in_a_real_process(self):
        self.unreachable()
        raw = self.dir / "raw.json"
        script = [sys.executable, t.__file__, "resume", "--task", str(self.task), "--weather", str(raw)]
        for left, data in ((1, b"[" * 200000), (0, b'{"latitude": 1' + b"0" * 400 + b', "longitude": 1}')):
            raw.write_bytes(data)
            done = subprocess.run(script, capture_output=True, env={**os.environ, "PYTHONIOENCODING": "cp1252"})
            self.assertEqual((done.returncode, done.stderr), (3, b""))
            out = json.loads(done.stdout)
            self.assertEqual(out["resumes_left"], left)
            self.assertNotIn(str(self.dir), json.dumps(out))

    def test_network_retry_clears_the_host_request(self):
        self.unreachable()
        self.weather.return_value = {"status": "not_found", "source": "Open-Meteo", "reason": "no sample"}
        self.assertNotIn("weather_request", self.cli("resume")[1])
        self.assertEqual(self.cli("resume", "--weather", self.raw_weather())[0], 2)

    def test_resume_limit(self):
        self.weather.return_value = {"status": "unavailable", "source": "Open-Meteo", "reason": "URLError"}
        self.plan(self.venue())
        self.assertEqual([self.cli("resume")[0] for _ in range(3)], [3, 3, 2])
        self.assertEqual(self.cli("status")[0], 3)

    def test_no_failure_ever_changes_the_policy(self):
        for field, result in itertools.product(("coordinates", "timezone", "scene"), ("empty", "error")):
            for request in ("default", "new_time"):
                with self.subTest(field=field, result=result, request=request):
                    intake = self.venue(light_request=request, lookups={field: self.miss(result)})
                    task = self.direct(intake)
                    self.assertEqual((task["stage"], task["policy"], task["context"]),
                                     ("blocked", t.resolve(intake), None))
        for state in ("unavailable", "not_found"):
            self.weather.return_value = {"status": state, "source": "Open-Meteo", "reason": "x"}
            task = self.direct(self.venue())
            self.assertEqual((task["stage"], task["policy"]["light"], task["context"]), ("blocked", "venue", None))

    # ---- policy
    def test_policy_table_and_unknown_values(self):
        self.assertEqual(t.LIGHT, {
            ("portrait", "venue", "default"): "venue", ("portrait", "venue", "new_time"): "venue",
            ("portrait", "venue", "keep_source"): "source", ("text", "none", "default"): "none"})
        for change in ({"light_request": "unknown"}, {"mood": "tired"}, {"place": "real_other"}, {"surprise": 1},
                       {"time_source": "now"}, {"entry": "replace"}, {"entry": "note"}, {"operation": "optimize"},
                       {"entry": "diary"}, {"limited_space": "yes"}):
            self.assertEqual(self.plan(self.venue(**change))[0], 2, change)
        self.assertFalse(self.task.exists())

    def test_camera(self):
        for scene, camera, mode in (("table", "auto", "friend"), ("table", "selfie", "selfie"), ("entrance", "auto", "selfie")):
            intake = self.venue(entry="photo", scene=scene, camera=camera)
            self.assertEqual(self.direct(intake)["camera"]["mode"], mode)

    # ---- review binding, order and limits
    def test_missing_unknown_and_unobserved_checks(self):
        self.plan(self.venue())
        self.cli("prompt")
        record = self.candidate("one")
        for edit in ({"target_time": "drop"}, {"extra": True}, {"identity": None}, {"identity": "not_applicable"}):
            checks = {**record["checks"], **edit}
            checks = {k: v for k, v in checks.items() if v != "drop"}
            self.assertEqual(self.submit({**record, "checks": checks})[0], 2)
        self.assertEqual(self.cli("status")[1]["stage"], "inspecting")

    def test_image_and_reference_replacement(self):
        self.plan(self.venue())
        self.cli("prompt")
        record = self.candidate("one")
        self.image("one", "swapped")
        self.assertEqual(self.submit(record)[0], 2)
        self.image("one")
        self.assertEqual(self.submit(record)[0], 0)
        self.image("one", "swapped again")
        self.assertEqual(self.deliver("one")[0], 2)
        self.task.unlink()
        self.plan(self.venue())
        self.image("scene", "another scene")
        self.assertEqual(self.cli("prompt")[0], 2)

    def test_skipped_steps(self):
        self.plan(self.venue())
        self.assertEqual(self.cli("review", "--image", self.image("one"))[0], 2)
        self.assertEqual(self.deliver("one")[0], 2)
        self.cli("prompt")
        self.assertEqual(self.deliver("one")[0], 2)
        self.assertEqual(self.cli("review", "--image", self.scene)[0], 2)

    def test_interruption_and_overwrite(self):
        intake = self.venue()
        self.plan(intake)
        self.assertEqual(self.plan(intake)[0], 2)
        first = self.cli("prompt")[1]
        self.assertEqual(self.cli("prompt")[1], first)
        record = self.candidate("one")
        again = self.cli("review", "--image", str(self.dir / "one"))[1]["template"]
        self.assertEqual(again["image_sha256"], record["image_sha256"])
        status = self.cli("status")[1]
        self.assertEqual((status["stage"], status["remaining"]["initial"]), ("inspecting", 0))
        self.assertEqual(self.submit(record)[0], 0)
        self.assertEqual(self.submit(record)[0], 2)
        self.assertEqual(self.weather.call_count, 1)

    def test_retry_limit_and_unresolved_delivery(self):
        for failed, code in (("exposure", 0), ("identity", 1)):
            self.plan(self.venue())
            for i, recovery in enumerate(("repair", "repair", "regenerate", "repair")):
                self.cli("prompt")
                result = self.submit(self.candidate(f"{failed}{i}", (failed,), recovery))
                self.assertEqual(result[0], 1)
            self.assertEqual(result[1]["verdict"], "EXHAUSTED")
            self.assertEqual(self.cli("prompt")[0], 2)
            got, out = self.deliver(f"{failed}3")
            self.assertEqual((got, out["verdict"]), (code, "HOLD" if code else "QUALITY_UNRESOLVED"))
            self.task.unlink()

    def test_used_up_recovery_is_rejected(self):
        self.plan(self.venue())
        self.cli("prompt")
        self.submit(self.candidate("a", ("exposure",), "regenerate"))
        self.cli("prompt")
        record = self.candidate("b", ("exposure",), "regenerate")
        self.assertEqual(self.submit(record)[0], 2)
        self.assertEqual(self.submit({**record, "recovery": "repair"})[0], 1)

    def test_watermark_edit_needs_new_review(self):
        self.plan(self.source())
        self.cli("prompt")
        self.submit(self.candidate("one"))
        record = self.candidate("clean")
        self.assertEqual(self.deliver("one")[0], 2)
        self.submit(record)
        self.assertEqual(self.deliver("clean")[0], 0)

    def test_watermark_edit_limit(self):
        self.plan(self.source())
        self.cli("prompt")
        self.submit(self.candidate("one"))
        for name in ("edit1", "edit2"):
            self.assertEqual(self.submit(self.candidate(name))[0], 0)
        self.assertEqual(self.cli("review", "--image", self.image("edit3"))[0], 2)
        self.assertEqual(self.deliver("edit2")[0], 0)

    def test_review_of_another_image_or_task_is_rejected(self):
        self.plan(self.venue())
        self.cli("prompt")
        record = self.candidate("one")
        for wrong in ({"image_sha256": t.digest(self.scene)}, {"task_id": "other"}):
            self.assertEqual(self.submit({**record, **wrong})[0], 2)
        self.assertEqual(self.submit(record)[0], 0)

    def test_watermark_gate_holds_delivery(self):
        self.plan(self.source())
        self.cli("prompt")
        self.submit(self.candidate("one"))
        image = self.dir / "one"
        mark = {"inspected": True, "sha256": t.digest(image), "clean_regions": dict.fromkeys(t.watermark_gate.REGIONS, True),
                "marks": [{"kind": "overlay", "permission": "remove", "region": "full"}]}
        args = ("--image", str(image), "--watermark")
        code, out = self.cli("deliver", *args, self.write("mark.json", mark))
        self.assertEqual((code, out["verdict"]), (1, "HOLD"))
        mark["marks"] = [{"kind": "provenance", "permission": "preserve", "region": "full"}]
        self.assertEqual(self.cli("deliver", *args, self.write("mark.json", mark))[0], 0)

    # ---- found by independent review
    def test_result_survives_a_non_utf8_console(self):
        env = {**os.environ, "PYTHONIOENCODING": "cp1252", "PYTHONUTF8": "0"}

        def run(*args):
            done = subprocess.run([sys.executable, t.__file__, *args, "--task", str(self.task)], capture_output=True, env=env)
            return done.returncode, json.loads(done.stdout)

        self.plan(self.source())
        self.cli("prompt")
        self.submit(self.candidate("one"))
        mark = {"inspected": True, "marks": [], "sha256": t.digest(self.dir / "one"),
                "clean_regions": dict.fromkeys(t.watermark_gate.REGIONS, True)}
        code, out = run("deliver", "--image", str(self.dir / "one"), "--watermark", self.write("m.json", mark))
        self.assertEqual((code, out["verdict"]), (0, "DELIVER"))
        self.assertEqual(run("status")[1]["outcome"]["disclosure"], out["disclosure"])
        self.task.unlink()
        code, out = run("plan", "--intake", self.write("i.json", self.venue(lookups={"coordinates": self.miss("error")})))
        self.assertEqual(code, 3)
        self.assertIn("查不到", out["messages"][0])

    def test_any_supplied_picture_is_required(self):
        for role in ("outfit", "expression"):
            self.blocked(self.venue(lookups={role: self.miss("error")}), role, "unavailable")
            self.task.unlink()
            picked = self.image("picked")
            self.assertEqual(self.plan(self.venue(lookups={role: self.found(picked)}))[0], 0)
            self.assertIn(str(Path(picked).resolve()), self.cli("prompt")[1]["attach"])
            child = self.dir / "child.json"
            new = self.image("new")
            change = {"requested_assets": [role], "lookups": {role: self.found(new)}}
            self.assertEqual(self.cli("plan", "--intake", self.write("c.json", change), "--parent", str(self.task),
                                      "--action", "add", task=child)[0], 0)
            self.assertIn(str(Path(new).resolve()), self.cli("prompt", task=child)[1]["attach"])
            child.unlink()
            self.task.unlink()

    def test_damaged_or_missing_lookup_picture_stops_and_can_resume(self):
        for field in ("scene", "outfit"):
            for data, status in ((b"", "unavailable"), (b"<html>", "unavailable"), (None, "not_found")):
                path = self.dir / "broken"
                path.write_bytes(data or b"")
                if data is None:
                    path.unlink()
                record = {**self.found(str(path)), **({"setting": "outdoor"} if field == "scene" else {})}
                out = self.blocked(self.venue(lookups={field: record}), field, status)
                self.assertNotIn(str(self.dir), out["messages"][0])
                more = {field: {"subject_id": "V1", "attempts": [{"source": "other", "result": "empty"}]}}
                self.assertEqual(self.cli("resume", "--lookups", self.write("more.json", more))[0], 3)
                good = {**record, "value": self.image("good"), "attempts": [{"source": "third", "result": "found"}]}
                self.assertEqual(self.cli("resume", "--lookups", self.write("more.json", {field: good}))[0], 0)
                self.task.unlink()

    def test_lost_repair_base_moves_on(self):
        for prompted in (False, True):
            self.plan(self.venue())
            self.cli("prompt")
            self.submit(self.candidate("one", ("exposure",), "repair"))
            if prompted:
                self.cli("prompt")
            self.assertEqual(self.cli("review", "--lost")[0], 2)
            left = self.cli("status")[1]["remaining"]
            self.assertEqual(self.lose("one")[1]["next_kind"], "regenerate")
            self.assertEqual(self.cli("status")[1]["remaining"], left)
            self.assertEqual(self.cli("prompt")[0], 0)
            self.task.unlink()

    def test_lost_repair_base_without_regenerations_is_exhausted(self):
        self.plan(self.venue())
        self.cli("prompt")
        self.submit(self.candidate("one", ("exposure",), "regenerate"))
        self.cli("prompt")
        self.submit(self.candidate("two", ("exposure",), "repair"))
        self.assertEqual(self.lose("two")[1]["verdict"], "EXHAUSTED")
        # Repairs are left but have no base, so a failed watermark edit must not reopen them.
        self.assertEqual(self.cli("status")[1]["remaining"]["repair"], 2)
        self.assertEqual(self.submit(self.candidate("edit", ("exposure",), "repair"))[1]["stage"], "exhausted")

    def test_bad_files_do_not_crash_or_show_paths(self):
        self.plan(self.source())
        self.cli("prompt")
        self.submit(self.candidate("one"))
        for bad in ([], {"inspected": True, "marks": [1]}, None):
            code, out = self.cli("deliver", "--image", str(self.dir / "one"), "--watermark", self.write("m.json", bad))
            self.assertIn(code, (1, 2))
            if not isinstance(bad, dict):
                self.assertIn("must be a JSON object", out["message"])
        code, out = self.cli("deliver", "--image", str(self.dir / "one"), "--watermark", str(self.dir / "absent"))
        self.assertEqual(code, 2)
        self.assertNotIn(str(self.dir), out["message"])

    def test_failed_watermark_edit_can_be_redone_or_dropped(self):
        for choice in ("redo", "drop", "regenerate"):
            self.plan(self.source())
            self.cli("prompt")
            self.submit(self.candidate("one"))
            recovery = "regenerate" if choice == "regenerate" else "repair"
            out = self.submit(self.candidate("edit1", ("exposure",), recovery))[1]
            self.assertEqual(out["stage"], "repair" if choice == "regenerate" else "approved")
            if choice == "redo":
                self.assertEqual(self.submit(self.candidate("edit2"))[0], 0)
            if choice != "regenerate":
                self.assertEqual(self.deliver("edit2" if choice == "redo" else "one")[0], 0)
            self.task.unlink()

    def test_unresolved_image_can_have_its_watermark_removed(self):
        for failed, verdict in (("exposure", "QUALITY_UNRESOLVED"), ("identity", "HOLD")):
            self.plan(self.venue())
            for i in range(4):
                self.cli("prompt")
                self.submit(self.candidate(f"{failed}{i}", (failed,), "regenerate" if i == 2 else "repair"))
            self.assertEqual(self.cli("status")[1]["stage"], "exhausted")
            out = self.submit(self.candidate(failed + "edit", (failed,), "repair"))[1]
            self.assertEqual(out["stage"], "exhausted")
            self.assertEqual(self.deliver(failed + "edit")[1]["verdict"], verdict)
            self.task.unlink()

    def test_keep_source_checks_setting_and_new_scene_light(self):
        indoor = self.source(setting="indoor")
        for setting, code in (("outdoor", 2), ("indoor", 0)):
            indoor["lookups"]["scene"]["setting"] = setting
            self.assertEqual(self.plan(indoor)[0], code)
        inside = {**self.found(self.image("inside")), "setting": "indoor"}
        child, args = self.dir / "child.json", ("--parent", str(self.task), "--action", "add")
        change = {"lookups": {"scene": inside}}
        self.assertEqual(self.cli("plan", "--intake", self.write("c.json", change), *args, task=child)[0], 2)
        change["observation"] = "evening lamp from right"
        self.assertEqual(self.cli("plan", "--intake", self.write("c.json", change), *args, task=child)[0], 0)
        self.assertIn("evening lamp", self.cli("prompt", task=child)[1]["prompt"])

    def test_wrong_skill_folder_and_time_without_hour_are_errors(self):
        self.assertEqual(self.plan(self.venue(skill_dirs=[str(self.dir / "absent")]))[0], 2)
        for time in ("2026-12-01", "20261201", "noon"):
            self.assertEqual(self.plan(self.venue(time=time))[0], 2, time)
        self.assertFalse(self.task.exists())

    def test_json_with_bom_is_accepted(self):
        path = Path(self.write("bom.json", self.venue()))
        path.write_bytes(b"\xef\xbb\xbf" + path.read_bytes())
        self.assertEqual(self.cli("plan", "--intake", str(path))[0], 0)

    def lose(self, name):
        (self.dir / name).unlink()
        return self.cli("review", "--lost")

    def test_lost_image_costs_an_attempt_and_can_continue(self):
        self.plan(self.venue())
        self.assertEqual(self.cli("review", "--lost")[0], 2)
        self.cli("prompt")
        self.candidate("one")
        self.assertEqual(self.cli("review", "--lost")[0], 2)  # still intact
        code, out = self.lose("one")
        self.assertEqual((code, out["next_kind"]), (1, "regenerate"))
        self.assertEqual(self.cli("status")[1]["remaining"]["initial"], 0)
        self.assertNotIn("Fix these", self.cli("prompt")[1]["prompt"])
        self.candidate("two")
        self.assertEqual(self.lose("two")[1]["verdict"], "EXHAUSTED")

    def test_lost_repair_returns_to_the_reviewed_base(self):
        self.plan(self.venue())
        self.cli("prompt")
        self.submit(self.candidate("one", ("exposure",), "repair"))
        self.cli("prompt")
        self.candidate("two")
        self.assertEqual(self.lose("two")[1]["next_kind"], "repair")
        out = self.cli("prompt")[1]
        self.assertIn("Fix these failed checks: exposure", out["prompt"])
        self.assertEqual(out["attach"][-1], str((self.dir / "one").resolve()))

    def test_lost_watermark_edit_returns_to_the_approved_image(self):
        self.plan(self.source())
        self.cli("prompt")
        self.submit(self.candidate("one"))
        self.candidate("clean")
        self.assertEqual(self.lose("clean")[1]["stage"], "approved")
        self.assertEqual(self.cli("status")[1]["remaining"]["watermark"], 1)
        self.assertEqual(self.deliver("one")[0], 0)

    def test_lost_approved_image(self):
        self.plan(self.source())
        self.cli("prompt")
        self.submit(self.candidate("one"))
        self.assertEqual(self.lose("one")[1]["next_kind"], "regenerate")

    # ---- add / revise
    def test_children_inherit_mode_time_and_weather(self):
        self.plan(self.venue(time_source="now", time=None))
        self.cli("prompt")
        self.submit(self.candidate("one"))
        parent = json.loads(self.task.read_text(encoding="utf-8"))
        inside = {**self.found(self.image("inside")), "setting": "indoor"}
        changes = {"add": {"scene": "table", "setting": "indoor", "lookups": {"scene": inside}}, "revise": {}}
        for action, change in changes.items():
            child = self.dir / f"{action}.json"
            args = ("--parent", str(self.task), "--action", action)
            self.assertEqual(self.cli("plan", "--intake", self.write("c.json", {"time": "2026-12-01T10:00"}),
                                      *args, task=child)[0], 2)
            self.assertEqual(self.cli("plan", "--intake", self.write("c.json", change), *args, task=child)[0], 0)
            got = json.loads(child.read_text(encoding="utf-8"))
            for key in ("timestamp", "weather"):
                self.assertEqual(got["context"][key], parent["context"][key])
            self.assertEqual(got["policy"]["light"], "venue")
        self.assertIn(parent["approved"]["path"], self.cli("prompt", task=self.dir / "revise.json")[1]["attach"])
        self.assertEqual(self.weather.call_count, 1)


if __name__ == "__main__":
    unittest.main()
