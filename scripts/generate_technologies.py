"""Build two station layouts from the same inventory and Simple Icons 16.41.0 paths."""
import html
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ITEMS = json.loads((ROOT / "docs/technology-inventory.json").read_text(encoding="utf8"))
ICONS = json.loads(Path(__file__).with_name("icons.json").read_text(encoding="utf8"))
CATEGORIES = {}
for entry in ITEMS:
    if entry["status"] == "Used":
        CATEGORIES.setdefault(entry["category"], []).append(entry)


def generate_svg(mobile=False):
    columns = 2 if mobile else 3
    cell = 178 if mobile else 168
    width = cell * columns + 24
    y = 12
    lines = []
    for i, (heading, items) in enumerate(CATEGORIES.items(), 1):
        title = html.escape(heading.upper())
        lines.append(f'<path d="M12 {y+15}H{width-12}" stroke="#283446"/>')
        lines.append(f'<rect x="12" y="{y}" width="{len(title)*9+62}" height="28" fill="#0c1019"/>')
        lines.append(f'<text x="13" y="{y+20}" fill="#ff7579" font-family="monospace" font-size="14">{i:02} — {title}</text>')
        y += 35
        for j, item in enumerate(items):
            x = 14 + (j % columns) * cell
            cy = y + (j // columns) * 34
            name = html.escape(item["technology"].upper())
            if item["icon"]:
                path = ICONS[item["icon"]]
                lines.append(f'<path transform="translate({x} {cy}) scale(.82)" fill="#d9e0ec" d="{path}"/>')
            else:
                lines.append(f'<path transform="translate({x} {cy})" d="M2 10L10 2L18 10L10 18Z M6 10H14" fill="none" stroke="#a3b1c7" stroke-width="2"/>')
            size = 12 if len(name) > 14 else 14
            lines.append(f'<text x="{x+27}" y="{cy+15}" font-size="{size}">{name}</text>')
        y += ((len(items) + columns - 1) // columns) * 34 + 8
    return "\n".join([
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {y}" role="img">',
        '<title>Technologies I use</title>',
        f'<rect width="{width}" height="{y}" fill="#0c1019" rx="10"/>',
        '<g font-family="Arial, sans-serif" font-weight="bold" fill="#eff3fb">',
        *lines, '</g></svg>', ''
    ])


if __name__ == "__main__":
    for mobile, suffix in [(False, ""), (True, "-mobile")]:
        target = ROOT / f"assets/night-line/technologies{suffix}.svg"
        target.write_text(generate_svg(mobile), encoding="utf8", newline="\n")
