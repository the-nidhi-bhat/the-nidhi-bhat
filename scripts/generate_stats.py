"""Render public GitHub stats without third-party badge services."""
import json
import os
from pathlib import Path
from urllib.request import urlopen


def fetch(path):
    user = os.getenv("GITHUB_REPOSITORY_OWNER", "the-nidhi-bhat")
    with urlopen(f"https://api.github.com/users/{user}{path}", timeout=20) as response:
        return json.load(response)


def main():
    profile = fetch("")
    repos = []
    for page in range(1, (profile["public_repos"] + 99) // 100 + 1):
        batch = fetch(f"/repos?type=owner&per_page=100&page={page}")
        if not batch:
            raise ValueError("Incomplete repository list")
        repos.extend(batch)
    if len({r["id"] for r in repos}) != profile["public_repos"]:
        raise ValueError("Repository count changed during refresh")
    stars = sum(r["stargazers_count"] for r in repos if not r["fork"])
    badges = [
        ("portfolio", "Portfolio", 96, "#ff818b", "M3 16L16 3M5 3H16V14"),
        ("linkedin", "LinkedIn", 92, "#a7caff", "M3 16V7M3 3V4M8 16V7M8 11Q16 2 16 12V16"),
        ("email", "Email", 76, "#98e7cc", "M1 4H17V15H1ZM1 4L9 11L17 4"),
        ("repos", f"{len(repos)} repos", 89, "#a7caff", "M2 2H16V16H2ZM6 2V16M9 6H13"),
        ("stars", f"{stars} stars", 82, "#ff818b", "M9 1L11 6L17 7L13 11L14 17L9 14L4 17L5 11L1 7L7 6Z"),
        ("followers", f"{profile['followers']} followers", 110, "#98e7cc", "M13 6A4 4 0 1 1 5 6A4 4 0 1 1 13 6M2 17Q3 9 9 12Q15 9 16 17"),
    ]
    for name, label, width, color, icon in badges:
        width += max(0, sum(c.isdigit() for c in label) - 2) * 8
        svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="34" role="img">
<title>{label}</title>
<rect width="100%" height="100%" rx="7" fill="#101621"/>
<path transform="translate(9 8)" d="{icon}" stroke="{color}" stroke-width="1.6" stroke-linejoin="round" stroke-linecap="round" fill="none"/>
<text x="33" y="22" font-family="Arial, sans-serif" font-size="13" font-weight="bold" fill="#e4eaf4">{label}</text>
</svg>
"""
        Path(f"assets/night-line/link-{name}.svg").write_text(svg, encoding="utf8", newline="\n")


if __name__ == "__main__":
    main()
