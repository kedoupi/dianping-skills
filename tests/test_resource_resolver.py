import io
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock
from urllib.error import HTTPError, URLError

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skills/dianping-assistant/scripts"))
import resource_resolver as r

PNG = (b"\x89PNG\r\n\x1a\n" + b"\x00\x00\x00\x07tEXtfixture\x00\x00\x00\x00"
       + b"\x00\x00\x00\x00IEND\xaeB`\x82")


class ResolverTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.skill = self.root / "skill"
        (self.skill / "assets").mkdir(parents=True)

    def file(self, name, data=PNG):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        return str(path)

    def find(self, name="CHARACTER_REFERENCE_PATH", **kw):
        options = {"env": {}, "skills": [self.skill], **kw}
        result = r.resolve(name, self.root / "out", **options)
        # Only the private task copy may be named; never the place it came from.
        shown = json.dumps(result["attempts"], ensure_ascii=False)
        self.assertNotIn(str(self.root), shown)
        self.assertNotIn("://", shown)
        return result

    def test_nothing_configured(self):
        result = self.find()
        self.assertEqual((result["status"], result["configured"]), ("not_found", False))
        self.assertTrue(all(a["result"] == "empty" for a in result["attempts"]))

    def test_order_skips_only_unset_levels(self):
        fixed = self.file("skill/assets/portrait.webp", PNG + b"fixed")
        self.assertTrue(Path(self.find()["value"]).read_bytes().endswith(b"fixed"))
        env = {"CHARACTER_REFERENCE_PATH": self.file("env.png", PNG + b"env")}
        self.assertTrue(Path(self.find(env=env)["value"]).read_bytes().endswith(b"env"))
        project = self.file("project.png", PNG + b"project")
        self.assertTrue(Path(self.find(env=env, project=project)["value"]).read_bytes().endswith(b"project"))
        mine = self.file("mine.png", PNG + b"mine")
        self.assertTrue(Path(self.find(env=env, project=project, explicit=mine)["value"]).read_bytes().endswith(b"mine"))
        self.assertTrue(Path(fixed).exists())

    def test_missing_or_damaged_source_never_falls_through(self):
        self.file("skill/assets/portrait.webp")
        for data, status in ((None, "not_found"), (b"not an image", "unavailable"), (PNG[:-12], "unavailable")):
            path = str(self.root / "absent.png") if data is None else self.file("bad.png", data)
            result = self.find(explicit=path)
            self.assertEqual((result["status"], result["configured"], len(result["attempts"])), (status, True, 1))
            self.assertNotIn("value", result)

    def test_permission_error_is_not_reported_as_absent(self):
        for blocked in ("resource-config.json", "portrait.webp"):
            original = Path.read_bytes

            def read(path):
                if path.name == blocked:
                    raise PermissionError
                return original(path)

            with mock.patch.object(Path, "read_bytes", read):
                result = self.find()
            self.assertEqual((result["status"], result["configured"]), ("unavailable", True), blocked)

    def test_config_is_relative_to_itself_and_invalid_config_stops(self):
        self.file("skill/assets/me.png")
        config = self.file("skill/assets/resource-config.json", b'{"CHARACTER_REFERENCE_PATH": "me.png"}')
        self.assertEqual(self.find()["status"], "found")
        self.file("skill/assets/portrait.webp")
        for bad in (b"{", b"[]", b'{"CHARACTER_REFERENCE_PATH": 1}'):
            Path(config).write_bytes(bad)
            self.assertEqual(self.find()["status"], "unavailable")

    def test_other_skills_only_when_passed_explicitly(self):
        self.file("other/assets/portrait.webp")
        self.assertEqual(self.find()["status"], "not_found")
        self.assertEqual(self.find(skills=[self.skill, self.root / "other"])["status"], "found")

    def test_dataset_must_be_a_nonempty_list_of_records(self):
        for data, status in ((b'[{"id": 1}]', "found"), (b"[]", "unavailable"), (b"{}", "unavailable"),
                             (b"[1]", "unavailable"), (b"\xff", "unavailable")):
            result = self.find("COSTUME_DATASET_PATH", explicit=self.file("c.json", data))
            self.assertEqual(result["status"], status, data)

    def test_network_results(self):
        url = "https://example.invalid/private.png"

        def http(code):
            return HTTPError(url, code, "x", {}, io.BytesIO())

        for error, status in ((http(404), "not_found"), (http(410), "not_found"), (http(403), "unavailable"),
                              (http(500), "unavailable"), (URLError("down"), "unavailable"), (TimeoutError(), "unavailable")):
            result = self.find(explicit=url, opener=mock.Mock(side_effect=error))
            self.assertEqual(result["status"], status, error)
        self.assertEqual(self.find(explicit=url, opener=lambda *a, **k: io.BytesIO(PNG))["status"], "found")
        with mock.patch.object(r, "MAX_BYTES", 10):
            self.assertEqual(self.find(explicit=url, opener=lambda *a, **k: io.BytesIO(PNG))["status"], "unavailable")
            self.assertEqual(self.find(explicit=self.file("big.png"))["status"], "unavailable")
        opener = mock.Mock()
        self.assertEqual(self.find(explicit="http://example.invalid/a.png", opener=opener)["status"], "unavailable")
        opener.assert_not_called()

    def test_redirect_must_stay_https(self):
        request = r.Request("https://example.invalid/a")
        handler = r.HttpsOnly()
        with self.assertRaises(URLError):
            handler.redirect_request(request, None, 302, "x", {}, "http://example.invalid/b")
        self.assertIsNotNone(handler.redirect_request(request, None, 302, "x", {}, "https://example.invalid/b"))

    def test_jpeg_thumbnail_end_marker_is_not_the_image_end(self):
        thumbnail = b"\xff\xe1\x00\x06\xff\xd8\xff\xd9"
        scan = b"\xff\xda\x00\x02" + b"pixels"
        for data, status in ((thumbnail + scan, "unavailable"), (thumbnail, "unavailable"),
                             (thumbnail + scan + b"\xff\xd9", "found")):
            result = self.find(explicit=self.file("photo.jpg", b"\xff\xd8" + data))
            self.assertEqual(result["status"], status)
        fake = PNG[:-12] + b"IEND"
        self.assertEqual(self.find(explicit=self.file("fake.png", fake))["status"], "unavailable")

    def test_unusual_errors_stay_private(self):
        for value in ("https://example.invalid/private name.png", "~no-such-user-for-test/me.png"):
            self.assertEqual(self.find(explicit=value)["status"], "not_found" if os.name == "nt" and value[0] == "~"
                             else "unavailable")

    def test_cli_rejects_a_wrong_skill_folder(self):
        import subprocess
        done = subprocess.run([sys.executable, r.__file__, "CHARACTER_REFERENCE_PATH", "--output-dir",
                               str(self.root / "cli"), "--skill-dir", str(self.root / "absent")], capture_output=True)
        self.assertEqual(done.returncode, 2)

    def test_cli_exit_codes(self):
        import subprocess
        env = {k: v for k, v in os.environ.items() if k not in r.RESOURCES}
        command = [sys.executable, r.__file__, "CHARACTER_REFERENCE_PATH", "--output-dir", str(self.root / "cli")]
        self.assertEqual(subprocess.run(command, env=env, capture_output=True).returncode, 3)
        done = subprocess.run(command + ["--explicit", self.file("me.png")], env=env, capture_output=True)
        self.assertEqual((done.returncode, json.loads(done.stdout)["status"]), (0, "found"))


if __name__ == "__main__":
    unittest.main()
