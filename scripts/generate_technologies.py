"""Render the curated gallery from the complete evidence file."""
import html
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ITEMS = json.loads((ROOT / "docs/technology-inventory.json").read_text(encoding="utf8"))
USED = {entry["technology"]: entry for entry in ITEMS if entry["status"] == "Used"}
ICONS = json.loads(Path(__file__).with_name("icons.json").read_text(encoding="utf8"))
CATEGORIES = [
    ("Languages & frontend", ["Python", "TypeScript", "React", "Next.js"],
     ["JavaScript", "Tailwind", "Vite"]),
    ("Motion & 3D", ["GSAP", "Three.js", "WebGL", "Anime.js"],
     ["ScrollTrigger", "Framer Motion", "GLSL"]),
    ("Backend & data stores", ["FastAPI", "Node.js", "Django", "PostgreSQL"],
     ["SQLite", "Firebase", "Supabase"]),
    ("AI & scientific data", ["Gemini", "PyTorch", "NumPy", "pandas"],
     ["scikit-learn", "SciPy", "LangGraph"]),
    ("Design & testing", ["shadcn/ui", "Lucide", "Vitest", "pytest"],
     ["Playwright", "axe-core", "Lighthouse"]),
    ("Tools & deployment", ["Git", "GitHub", "Docker", "Vercel"],
     ["Actions", "GitHub Pages"]),
]


def generate_svg(mobile=False):
    cols = 1 if mobile else 2
    width = cols * 380
    row = 152 if mobile else 202
    height = row * (len(CATEGORIES) // cols) + 12
    lines = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" role="img">',
        '<title>Technologies I use</title>',
        f'<rect width="{width}" height="{height}" fill="#0a0e16" rx="12"/>',
        '<g font-family="Arial, sans-serif" text-anchor="middle" fill="#eef1f6">',
    ]
    for i, (title, primary, support) in enumerate(CATEGORIES):
        x = (i % cols) * 380
        y = (i // cols) * row + (9 if mobile else 21)
        lines.append(f'<g transform="translate({x} {y})">')
        lines.append('<rect x="20" y="10" width="4" height="14" fill="#ff5867"/>')
        lines.append(f'<text x="34" y="23" font-weight="bold" text-anchor="start" font-size="16" letter-spacing=".8">{html.escape(title.upper())}</text>')
        size = 30 if mobile else 38
        for j, name in enumerate(primary):
            center = 55 + 90 * j
            path = ICONS[USED[name]["icon"]]
            top = 39 if mobile else 49
            lines.append(f'<path transform="translate({center-size//2} {top}) scale({size/24:.5f})" d="{path}"/>')
            lines.append(f'<text x="{center}" y="{top+size+21}" font-size="15" fill="#d7dce6">{html.escape(name)}</text>')
        detail = "  ·  ".join(USED[name]["technology"] for name in support)
        lines.append(f'<text x="190" y="{119 if mobile else 142}" font-size="15" fill="#a8b6cb">{html.escape(detail)}</text>')
        lines.append('</g>')
    return "\n".join([*lines, '</g></svg>', ''])


if __name__ == "__main__":
    for mobile, suffix in [(False, ""), (True, "-mobile")]:
        target = ROOT / f"assets/night-line/technologies{suffix}.svg"
        target.write_text(generate_svg(mobile), encoding="utf8", newline="\n")
