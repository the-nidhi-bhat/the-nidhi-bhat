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
    stats = [
        ("Public repos", len(repos), "#9dbff7", "M3 3H20V21H3ZM7 3V21M11 8H16"),
        ("Stars", stars, "#ff737f", "M12 1L15 8L23 9L17 15L18 23L12 19L5 23L7 15L1 9L9 8Z"),
        ("Followers", profile["followers"], "#98e7cc", "M17 7A5 5 0 1 1 7 7A5 5 0 1 1 17 7M2 22Q3 10 12 14Q21 10 22 22"),
    ]
    lines = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 540 108" role="img">',
             '<title>' + ' · '.join(f"{n} {label}" for label,n,_,_ in stats) + '</title>',
             '<rect width="540" height="108" rx="10" fill="#0b0e17"/>',
             '<path d="M180 23V85M360 23V85" stroke="#2d3748"/>']
    for index, (label, value, color, icon) in enumerate(stats):
        lines.append(f"""<g transform="translate({90+180*index} 0)" text-anchor="middle">
<path transform="translate(-42 27)" d="{icon}" fill="none" stroke="{color}" stroke-width="2" stroke-linejoin="round"/>
<text x="17" y="51" font-family="monospace" font-size="32" font-weight="bold" fill="#faf5ef">{value}</text>
<text y="84" font-family="Arial,sans-serif" font-size="21" fill="#bdc9dc">{label}</text></g>""")
    Path("assets/night-line/stats.svg").write_text("\n".join(lines + ["</svg>", ""]), encoding="utf8", newline="\n")


if __name__ == "__main__":
    main()
