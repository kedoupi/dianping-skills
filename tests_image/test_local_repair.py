"""Needs Pillow, NumPy and SciPy. Runs in its own CI job and must never be skipped there."""
import os
import sys
import tempfile
import unittest
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skills/dianping-assistant/scripts"))
import local_repair

BOX = (5, 5, 15, 15)


class LocalRepairTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.source = self.root / "source.png"
        self.patch = self.root / "patch.png"
        Image.new("RGB", (80, 60), "red").save(self.source)
        Image.new("RGB", (10, 10), "blue").save(self.patch)

    def assert_refused(self, output, call):
        before = {p: p.read_bytes() for p in (self.source, self.patch, output)}
        with self.assertRaises(FileExistsError):
            call(output)
        for path, data in before.items():
            self.assertEqual(path.read_bytes(), data, path.name)

    def patch_to(self, output):
        local_repair.repair(self.source, self.patch, BOX, output)

    def test_patch_file_is_not_overwritten(self):
        self.assert_refused(self.patch, self.patch_to)

    def test_hardlink_to_source_is_not_overwritten(self):
        link = self.root / "link.png"
        os.link(self.source, link)
        self.assert_refused(link, self.patch_to)

    def test_automatic_mode_does_not_overwrite(self):
        photo = Image.new("RGB", (80, 60), (40, 40, 40))
        photo.paste((240, 240, 240), (20, 20, 40, 22))
        photo.save(self.source)
        link = self.root / "link.png"
        os.link(self.source, link)
        self.assert_refused(link, lambda out: local_repair.remove_light_overlay(self.source, (10, 10, 60, 40), out))

    def test_new_output_keeps_pixels_outside_box(self):
        output = self.root / "out.png"
        self.patch_to(output)
        with Image.open(output) as result:
            for x in range(result.width):
                for y in range(result.height):
                    inside = BOX[0] <= x < BOX[2] and BOX[1] <= y < BOX[3]
                    self.assertEqual(result.getpixel((x, y)), (0, 0, 255) if inside else (255, 0, 0))


if __name__ == "__main__":
    unittest.main()
