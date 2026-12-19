import json
import sys
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts.generate_technologies import CATEGORIES, generate_svg


class TechnologyAssetTests(unittest.TestCase):
    def test_category_count(self):
        self.assertEqual(len(CATEGORIES), 6)

    def test_generated_svg_is_valid(self):
        for mobile, suffix in [(False, ""), (True, "-mobile")]:
            svg = generate_svg(mobile)
            self.assertEqual(svg, Path(f"assets/night-line/technologies{suffix}.svg").read_text(encoding="utf8"))
            labels = [t.text for t in ET.fromstring(svg).iter("{http://www.w3.org/2000/svg}text")]
            inventory = json.loads(Path("docs/technology-inventory.json").read_text())
            used = {item["technology"] for item in inventory if item["status"] == "Used"}
            featured = [name for _, main, other in CATEGORIES for name in main + other]
            self.assertTrue(set(featured) <= used)
            self.assertEqual(len(featured), len(set(featured)))
            self.assertEqual(len(ET.fromstring(svg).findall(".//{*}path")), 24)
            for title, main, other in CATEGORIES:
                self.assertIn(title.upper(), labels)
                self.assertTrue(all(name in labels for name in main))
                self.assertIn("  ·  ".join(other), labels)
            self.assertEqual(len({i["category"] for i in inventory if i["status"] == "Used"}), 10)

    def test_inventory_is_machine_readable(self):
        inventory = json.loads(
            Path("docs/technology-inventory.json").read_text(encoding="utf-8")
        )
        names = {item["technology"] for item in inventory}
        self.assertIn("GSAP", names)
        self.assertIn("Three.js", names)
        used_names = {
            item["technology"] for item in inventory
            if item["status"] == "Used"
        }
        self.assertNotIn("Rust", used_names)
        self.assertIn("Docker", used_names)


if __name__ == "__main__":
    unittest.main()
