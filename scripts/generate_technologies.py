#!/usr/bin/env python3
import argparse
import html
import xml.etree.ElementTree as ET
from pathlib import Path


CATEGORIES = [
    ("01", "Languages & Core", [
        ("python", "Python"), ("c", "C"), ("cplusplus", "C++"), ("openjdk", "Java"),
        ("javascript", "JavaScript"), ("typescript", "TypeScript"), ("sql", "SQL"),
    ]),
    ("02", "Frontend & UI", [
        ("react", "React"), ("nextdotjs", "Next.js"), ("vite", "Vite"),
        ("html5", "HTML5"), ("css", "CSS3"), ("tailwindcss", "Tailwind"),
    ]),
    ("03", "Motion & Animation", [
        ("gsap", "GSAP"), ("gsap", "ScrollTrigger"), ("framer", "Framer Motion"),
        ("animedotjs", "Anime.js"), ("lenis", "Lenis"),
    ]),
    ("04", "3D & Creative Coding", [
        ("threedotjs", "Three.js"), ("r3f", "R3F"), ("drei", "Drei"),
        ("webgl", "WebGL"), ("glsl", "GLSL"), ("canvas", "Canvas"), ("svg", "SVG"),
    ]),
    ("05", "Backend & APIs", [
        ("nodedotjs", "Node.js"), ("fastapi", "FastAPI"), ("rest", "REST APIs"),
        ("python", "Python"),
    ]),
    ("06", "Data & Auth", [
        ("postgresql", "PostgreSQL"), ("firebase", "Firebase"),
        ("supabase", "Supabase"), ("sqlite", "SQLite"),
    ]),
    ("07", "AI & Data", [
        ("googlegemini", "Gemini API"), ("python", "Python AI"),
        ("geo", "Geospatial"), ("leaflet", "Leaflet"),
    ]),
    ("08", "UI & Components", [
        ("figma", "Figma"), ("radixui", "Radix UI"),
        ("shadcnui", "shadcn/ui"), ("lucide", "Lucide"),
    ]),
    ("09", "Testing & Quality", [
        ("vitest", "Vitest"), ("playwright", "Playwright"), ("axe", "axe-core"),
        ("lighthouse", "Lighthouse"), ("eslint", "ESLint"),
    ]),
    ("10", "Developer Delivery", [
        ("git", "Git"), ("github", "GitHub"), ("githubactions", "Actions"),
        ("vercel", "Vercel"), ("vscode", "VS Code"),
    ]),
]


CUSTOM_MARKS = {
    "sql": ("SQL", "#C3CBD7"), "lenis": ("L", "#86D9BC"),
    "r3f": ("R3F", "#86D9BC"), "drei": ("D", "#86D9BC"),
    "glsl": ("GLSL", "#C3CBD7"), "canvas": ("CANVAS", "#C3CBD7"),
    "svg": ("SVG", "#C3CBD7"), "rest": ("REST", "#C3CBD7"),
    "geo": ("GEO", "#86D9BC"), "axe": ("A", "#86D9BC"),
    "playwright": ("PW", "#86D9BC"), "vscode": ("VSC", "#C3CBD7"),
}


def icon_path(icon_dir: Path, slug: str):
    svg_path = icon_dir / f"{slug}.svg"
    if not svg_path.exists():
        return None
    root = ET.parse(svg_path).getroot()
    path = root.find("{http://www.w3.org/2000/svg}path")
    return path.attrib.get("d") if path is not None else None


def generate_svg(icon_dir: Path) -> str:
    lines = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 960 1024" role="img"',
        '     aria-labelledby="title desc">',
        '<title id="title">Technologies I use</title>',
        '<desc id="desc">Verified technologies across ten categories: languages, frontend, motion, 3D, backend, data and authentication, AI, UI components, quality and developer delivery.</desc>',
        '<rect width="960" height="1024" rx="18" fill="#0B0E14"/>',
        '<rect x="18" y="18" width="924" height="988" rx="12" fill="none" stroke="#E0231C" stroke-opacity=".28"/>',
        '<text x="44" y="58" fill="#F5F1EA" font-family="monospace" font-size="24" font-weight="700">TECHNOLOGIES I USE</text>',
        '<rect x="44" y="72" width="72" height="3" rx="2" fill="#E0231C"/>',
        '<text x="916" y="58" text-anchor="end" fill="#86D9BC" font-family="monospace" font-size="11">VERIFIED / IMPLEMENTED</text>',
    ]

    for index, (number, heading, items) in enumerate(CATEGORIES):
        col = index % 2
        row = index // 2
        x0 = 44 + col * 448
        y0 = 112 + row * 178
        panel_w = 424
        lines.append(f'<rect x="{x0}" y="{y0}" width="{panel_w}" height="152" rx="10" fill="#141922" stroke="#8CB9E8" stroke-opacity=".16"/>')
        lines.append(f'<text x="{x0 + 212}" y="{y0 + 30}" text-anchor="middle" fill="#FF6268" font-family="monospace" font-size="12" font-weight="700">{number} — {html.escape(heading.upper())}</text>')

        icon_step = panel_w / (len(items) + 1)
        for item_index, (slug, label) in enumerate(items, start=1):
            cx = x0 + icon_step * item_index
            cy = y0 + 82
            path = icon_path(icon_dir, slug)
            if path:
                lines.append(
                    f'<g transform="translate({cx - 14:.1f} {cy - 14:.1f}) scale(.875)">'
                    f'<path d="{path}" fill="#C3CBD7"/></g>'
                )
            elif slug in CUSTOM_MARKS:
                mark, color = CUSTOM_MARKS[slug]
                lines.append(f'<rect x="{cx - 15:.1f}" y="{cy - 15:.1f}" width="30" height="30" rx="6" fill="#202A38" stroke="#C3CBD7" stroke-opacity=".55"/>')
                lines.append(f'<text x="{cx:.1f}" y="{cy + 5:.1f}" text-anchor="middle" fill="{color}" font-family="monospace" font-size="8" font-weight="700">{html.escape(mark)}</text>')

            font_size = 9 if len(label) > 12 else 10
            lines.append(
                f'<text x="{cx:.1f}" y="{y0 + 132}" text-anchor="middle" fill="#F5F1EA"'
                f' font-family="monospace" font-size="{font_size}" font-weight="700">{html.escape(label.upper())}</text>'
            )

    lines.append('<text x="44" y="1002" fill="#8CB9E8" font-family="monospace" font-size="11">USED = IMPLEMENTED IN SOURCE · EXPERIMENTAL DEPENDENCIES ARE OMITTED</text>')
    lines.append('</svg>')
    return "\n".join(lines) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--icon-dir", default=r"C:\Users\theni\AppData\Local\Temp\simple-icons-audit\package\icons")
    parser.add_argument("--output", default="assets/night-line/technologies.svg")
    args = parser.parse_args()
    svg = generate_svg(Path(args.icon_dir))
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(svg, encoding="utf-8", newline="\n")
    print(f"Generated {output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
