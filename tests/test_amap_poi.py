import io
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skills/dianping-assistant/scripts"))
import amap_poi as amap


class AmapLookupTest(unittest.TestCase):
    def test_missing_key_preserves_web_route(self):
        with tempfile.TemporaryDirectory() as root:
            with patch.object(Path, "cwd", return_value=Path(root)), patch.dict(
                os.environ, {}, clear=True
            ), patch.object(amap, "urlopen") as request:
                result = amap.lookup("B0M2HH9GUE", None, None)
        request.assert_not_called()
        self.assertEqual(result["api_status"], "key_missing")
        self.assertIsNone(result["pois"])
        self.assertIn("poiid=B0M2HH9GUE", result["web_url"])

    def test_private_config_and_env_precedence(self):
        with tempfile.TemporaryDirectory() as root:
            config = Path(root) / "config.json"
            config.write_text('{"AMAP_WEB_SERVICE_KEY":"fixture"}')
            with patch.dict(os.environ, {"DIANPING_PRIVATE_CONFIG": str(config)}, clear=True):
                self.assertEqual(amap.resolve_key(), "fixture")
                with patch.dict(os.environ, {"AMAP_WEB_SERVICE_KEY":"override"}):
                    self.assertEqual(amap.resolve_key(), "override")
                config.write_text("invalid")
                self.assertEqual(amap.lookup(None, "venue", None)["api_status"], "config_error")

    def test_project_config_in_fresh_process(self):
        import subprocess
        with tempfile.TemporaryDirectory() as root:
            sources = Path(root) / "project_sources"
            sources.mkdir()
            config = sources / "03-dianping-private.json"
            config.write_text('{"AMAP_WEB_SERVICE_KEY":"fixture"}')
            code = ("import sys; sys.path.insert(0, sys.argv[1]); import amap_poi; "
                    "sys.exit(0 if amap_poi.resolve_key() == 'fixture' else 1)")
            command = [sys.executable, "-c", code, str(Path(amap.__file__).parent)]
            child_env = {k: v for k, v in os.environ.items() if k == "PYTHONDONTWRITEBYTECODE"}
            subprocess.run(command, cwd=root, env=child_env, check=True)
            (sources / "dianping-private.json").write_text("{}")
            with patch.object(Path, "cwd", return_value=Path(root)), patch.dict(os.environ, {}, clear=True):
                with self.assertRaises(ValueError):
                    amap.resolve_key()

    def test_api_outcomes(self):
        for response, status in [
            ({"status":"0","infocode":"10001"}, "api_error"),
            ({"status":"1","pois":[]}, "ok"),
            ({"status":"1","pois":[{"photos":[{"url":"https://example.org/p.jpg"}]}]}, "ok"),
            ({"status":"1"}, "invalid_response"),
        ]:
            with self.subTest(status=status), patch.object(amap, "resolve_key", return_value="test"), patch.object(
                amap, "urlopen", return_value=io.BytesIO(json.dumps(response).encode())
            ) as request:
                result = amap.lookup("B0M2HH9GUE", None, None)
                self.assertEqual(result["api_status"], status)
                self.assertIn("/detail?", request.call_args.args[0])
                self.assertIn("business%2Cphotos", request.call_args.args[0])
                if response.get("pois"):
                    self.assertEqual(result["pois"][0]["photos"], response["pois"][0]["photos"])
                elif status == "ok":
                    self.assertEqual(result["pois"], [])
                else:
                    self.assertIsNone(result["pois"])

    def test_unrelated_link_not_opened(self):
        with self.assertRaises(ValueError):
            amap.shared_id("https://example.org/test")
