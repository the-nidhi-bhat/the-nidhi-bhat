import re
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
README = (ROOT / "README.md").read_text(encoding="utf8")


class ProfileTests(unittest.TestCase):
    def test_images_and_links(self):
        for tag in re.findall(r"<img\b[^>]+>", README):
            self.assertRegex(tag, r'alt="[^"]+"')
        for path in re.findall(r'(?:\(|")(assets/[^")]+|docs/[^")]+)', README):
            self.assertTrue((ROOT / path).is_file(), path)
        for path in (ROOT / "assets/night-line").iterdir():
            self.assertIn(path.name, README)

    def test_project_gallery(self):
        section = README.split("## Selected work\n")[1].split("\n## Technologies I Use")[0]
        rows = re.findall(r"<tr>(.*?)</tr>", section, re.S)
        self.assertEqual([row.count("<td ") for row in rows], [2, 2, 2])
        images = re.findall(r'src="([^"]+)"', section)
        self.assertEqual(images, [f"assets/night-line/art{i}.gif" for i in range(6)])
        self.assertNotIn("![", section)
        for path in images:
            data = (ROOT / path).read_bytes()
            self.assertEqual(data[:6], b"GIF89a")
            self.assertEqual(data[6:10], b"\x20\x03\x2c\x01")
            self.assertIn(b"NETSCAPE2.0\x03\x01\x00\x00", data)

    def test_station_links(self):
        headings = [s.lower().replace(" ", "-") for s in re.findall(r"^## (.+)$", README, re.M)]
        stops = re.findall(r"\]\(#([^)]+)\)", README)
        self.assertEqual(len(stops), 5)
        for stop in stops:
            self.assertIn(stop, headings)

    def test_svg(self):
        for path in (ROOT / "assets").rglob("*.svg"):
            root = ET.parse(path).getroot()
            if path.parent.name != "night-line":
                continue
            self.assertIsNotNone(root.find("{*}title"), path)
            for element in root.iter():
                self.assertFalse(element.tag.endswith("}script"), path)
                if "dur" in element.attrib:
                    self.assertEqual(element.get("repeatCount"), "indefinite", path)
