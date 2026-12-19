#!/usr/bin/env python3
import argparse
import html
import json
import os
import sys
import urllib.error
import urllib.request
from datetime import date, datetime, timezone
from typing import Iterable, List, Mapping, Optional


GRAPHQL_URL = "https://api.github.com/graphql"
GRAPHQL_QUERY = """
query ContributionCalendar($login: String!, $from: DateTime, $to: DateTime) {
  user(login: $login) {
    contributionsCollection(from: $from, to: $to) {
      contributionCalendar {
        totalContributions
        weeks {
          contributionDays {
            contributionCount
            date
          }
        }
      }
    }
  }
}
"""

COLORS = ("#212a36", "#67313e", "#8a4652", "#b65364", "#e76b7a")


def color_for_count(count: int) -> str:
    if count <= 0:
        return COLORS[0]
    if count <= 2:
        return COLORS[1]
    if count <= 5:
        return COLORS[2]
    if count <= 9:
        return COLORS[3]
    return COLORS[4]


def fetch_contributions(token: str, login: str, from_date: Optional[str], to_date: Optional[str]) -> Mapping[str, object]:
    if not token:
        raise RuntimeError("A GitHub token is required")

    payload = json.dumps({
        "query": GRAPHQL_QUERY,
        "variables": {
            "login": login,
            "from": f"{from_date}T00:00:00Z" if from_date else None,
            "to": f"{to_date}T23:59:59Z" if to_date else None,
        },
    }).encode("utf-8")
    request = urllib.request.Request(
        GRAPHQL_URL,
        data=payload,
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "Accept": "application/vnd.github+json",
            "User-Agent": "nidhi-profile-contribution-generator",
        },
        method="POST",
    )

    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            body = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        raise RuntimeError(f"GitHub GraphQL HTTP {exc.code}") from exc
    except urllib.error.URLError as exc:
        raise RuntimeError(f"GitHub GraphQL request failed: {exc.reason}") from exc

    if "errors" in body:
        messages = "; ".join(error.get("message", "unknown error") for error in body["errors"])
        raise RuntimeError(f"GitHub GraphQL returned errors: {messages}")

    try:
        calendar = body["data"]["user"]["contributionsCollection"]["contributionCalendar"]
    except (KeyError, TypeError) as exc:
        raise RuntimeError("Unexpected GitHub GraphQL response") from exc

    if not isinstance(calendar, dict) or not isinstance(calendar.get("weeks"), list):
        raise RuntimeError("Contribution calendar missing required data")
    return calendar


def flatten_calendar(calendar: Mapping[str, object]) -> List[Mapping[str, object]]:
    days: List[Mapping[str, object]] = []
    for week in calendar["weeks"]:
        if not isinstance(week, dict):
            continue
        contribution_days = week.get("contributionDays", [])
        if not isinstance(contribution_days, list):
            continue
        for day in contribution_days:
            if isinstance(day, dict):
                days.append(day)
    return days


def generate_svg(calendar: Mapping[str, object], last_updated: str) -> str:
    days = flatten_calendar(calendar)
    if not days:
        raise RuntimeError("Contribution calendar contains no days")

    total = calendar.get("totalContributions")
    if not isinstance(total, int):
        raise RuntimeError("Contribution total is missing")

    start_date = date.fromisoformat(str(days[0]["date"]))
    end_date = date.fromisoformat(str(days[-1]["date"]))
    left = 41
    top = 72
    square = 14
    step_x = 17
    step_y = 18
    weeks = calendar["weeks"]
    width = max(960, left + len(weeks) * step_x + 18)

    lines = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} 233" role="img"',
        '     aria-labelledby="title desc">',
        '  <title id="title">GitHub contribution calendar</title>',
        f'  <desc id="desc">{total} contributions from {html.escape(start_date.isoformat())} to {html.escape(end_date.isoformat())}. Updated from GitHub GraphQL.</desc>',
        '  <rect width="100%" height="233" fill="#0c1019" rx="12"/>',
        '  <g font-family="monospace" font-size="18" fill="#c3cbd7">',
        f'    <text x="22" y="30" fill="#faf4ef" font-size="29">{total:,} contributions</text>',
        f'    <text x="{width - 23}" y="30" text-anchor="end">{html.escape(start_date.strftime("%d %b %Y"))} – {html.escape(end_date.strftime("%d %b %Y"))}</text>',
        f'    <text x="22" y="220" font-size="18">Updated {html.escape(last_updated)}</text>',
    ]

    for day_index, label in [(1, "M"), (3, "W"), (5, "F")]:
        lines.append(f'<text x="16" y="{top + day_index * step_y + 12}" font-size="15">{label}</text>')
    lines.append(f'<text x="{width-242}" y="220">Less</text>')
    for index, color in enumerate(COLORS):
        lines.append(f'<rect x="{width-185+index*21}" y="205" width="16" height="16" rx="3" fill="{color}"/>')
    lines.append(f'<text x="{width-72}" y="220">More</text>')

    seen_months = set()
    for week_index, week in enumerate(weeks):
        contribution_days = week["contributionDays"]
        for day in contribution_days:
            day_date = date.fromisoformat(str(day["date"]))
            count = day["contributionCount"]
            if not isinstance(count, int):
                raise RuntimeError(f"Invalid contribution count for {day_date.isoformat()}")
            weekday = (day_date.weekday() + 1) % 7
            x = left + week_index * step_x
            y = top + weekday * step_y
            title = html.escape(f"{day_date.isoformat()} · {count}", quote=True)
            lines.append(
                f'    <rect x="{x}" y="{y}" width="{square}" height="{square}" rx="3" '
                f'fill="{color_for_count(count)}"><title>{title}</title></rect>'
            )

        for day in contribution_days:
            day_date = date.fromisoformat(str(day["date"]))
            month_key = (day_date.year, day_date.month)
            if day_date.day == 1 and month_key not in seen_months:
                lines.append(
                    f'    <text x="{left + week_index * step_x}" y="59" font-size="14">{html.escape(day_date.strftime("%b"))}</text>'
                )
                seen_months.add(month_key)

    lines.extend([
        '  </g>',
        '  <g aria-label="Animated crimson spider" opacity="0.95">',
        '    <g>',
        '      <animateMotion dur="36s" repeatCount="indefinite" calcMode="paced"',
        '        path="M65 133 C160 62 210 200 330 134 S480 92 555 125 S660 195 760 126 S932 101 900 148 S765 174 680 126 S535 90 440 152 S290 160 215 116 S103 105 65 133 Z"/>',
        '      <g transform="scale(.74)" stroke="#160d19" stroke-width="2">',
        '      <g fill="none" stroke="#ffabb0" stroke-width="3" stroke-linecap="round">',
        '        <path d="M-4-5L-15-10L-19-17 M-6 2L-19 6L-22 14 M5-1L18-6L24-2 M5 6L13 11L15 18">',
        '          <animateTransform attributeName="transform" type="rotate" values="-7;7;-7" dur=".55s" repeatCount="indefinite"/>',
        '        </path>',
        '        <path d="M4-5L15-10L19-17 M6 2L19 6L22 14 M-5-1L-18-6L-24-2 M-5 6L-13 11L-15 18">',
        '          <animateTransform attributeName="transform" type="rotate" values="7;-7;7" dur=".55s" repeatCount="indefinite"/>',
        '        </path>',
        '      </g>',
        '      <ellipse cy="4" rx="8" ry="10" fill="#ed334f"/>',
        '      <circle cy="-7" r="6" fill="#ff6268"/>',
        '      <path d="M-4-9L-1-8V-6L-4-7 M4-9L1-8V-6L4-7" fill="white" stroke="none"/>',
        '      <path d="M-4 1L4 9H-4L4 1Z" fill="#43122a" stroke="none"/>',
        '      </g>',
        '    </g>',
        '  </g>',
        '</svg>',
        '',
    ])
    return "\n".join(lines)


def validate_calendar(calendar: Mapping[str, object]) -> None:
    days = flatten_calendar(calendar)
    if not days:
        raise RuntimeError("Contribution calendar contains no days")
    dates = [date.fromisoformat(str(day["date"])) for day in days]
    if len(dates) != len(set(dates)):
        raise RuntimeError("Contribution calendar contains duplicate dates")
    if any((b - a).days != 1 for a, b in zip(dates, dates[1:])):
        raise RuntimeError("Dates must be consecutive")
    for index, week in enumerate(calendar["weeks"]):
        entries = week["contributionDays"]
        if not entries or (index and date.fromisoformat(entries[0]["date"]).weekday() != 6) or len(entries) > 7:
            raise RuntimeError("Invalid Sunday week boundary")
    if any(type(d["contributionCount"]) is not int or d["contributionCount"] < 0 for d in days):
        raise RuntimeError("Invalid daily count")
    if not isinstance(calendar.get("totalContributions"), int):
        raise RuntimeError("Contribution total is not an integer")
    if sum(int(day["contributionCount"]) for day in days) != calendar["totalContributions"]:
        raise RuntimeError("Contribution total does not match daily counts")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Generate the Nidhi GitHub activity SVG")
    parser.add_argument("--username", default=os.environ.get("GITHUB_REPOSITORY_OWNER", "the-nidhi-bhat"))
    parser.add_argument("--token", default=os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN"))
    parser.add_argument("--from", dest="from_date")
    parser.add_argument("--to", dest="to_date")
    parser.add_argument("--output", default="assets/night-line/activity.svg")
    parser.add_argument("--last-updated")
    parser.add_argument("--fixture")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    today = datetime.now(timezone.utc).date()
    from_date, to_date = args.from_date, args.to_date
    last_updated = args.last_updated or today.isoformat()

    try:
        if args.fixture:
            with open(args.fixture, "r", encoding="utf-8") as handle:
                fixture = json.load(handle)
            calendar = fixture["contributionCalendar"]
        else:
            calendar = fetch_contributions(args.token, args.username, from_date, to_date)
        validate_calendar(calendar)
        svg = generate_svg(calendar, last_updated)
        os.makedirs(os.path.dirname(args.output) or ".", exist_ok=True)
        with open(args.output, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(svg)
        print(
            f"Generated {args.output}: "
            f"{calendar['totalContributions']} contributions, "
            f"{len(flatten_calendar(calendar))} days"
        )
        return 0
    except (OSError, RuntimeError, ValueError, json.JSONDecodeError) as exc:
        print(f"Activity generation failed: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
