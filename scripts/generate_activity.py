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
query ContributionCalendar($login: String!, $from: DateTime!, $to: DateTime!) {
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


def fetch_contributions(token: str, login: str, from_date: str, to_date: str) -> Mapping[str, object]:
    if not token:
        raise RuntimeError("A GitHub token is required")

    payload = json.dumps({
        "query": GRAPHQL_QUERY,
        "variables": {
            "login": login,
            "from": f"{from_date}T00:00:00Z",
            "to": f"{to_date}T23:59:59Z",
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
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} 215" role="img"',
        '     aria-labelledby="title desc">',
        '  <title id="title">GitHub contribution calendar</title>',
        f'  <desc id="desc">{total} contributions from {html.escape(start_date.isoformat())} to {html.escape(end_date.isoformat())}. Automatically updated daily.</desc>',
        '  <rect width="100%" height="215" fill="#0c1019" rx="12"/>',
        '  <g font-family="monospace" font-size="14" fill="#c3cbd7">',
        f'    <text x="22" y="30" fill="#faf4ef" font-size="18">{total} contributions</text>',
        f'    <text x="{width - 23}" y="30" text-anchor="end">{html.escape(start_date.strftime("%d %b %Y"))} – {html.escape(end_date.strftime("%d %b %Y"))}</text>',
        f'    <text x="22" y="204" font-size="11">Updated {html.escape(last_updated)}</text>',
    ]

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
                    f'    <text x="{left + week_index * step_x}" y="59">{html.escape(day_date.strftime("%b"))}</text>'
                )
                seen_months.add(month_key)

    lines.extend([
        '  </g>',
        '  <g aria-label="Animated crimson spider" opacity="0.95">',
        f'    <g transform="translate({left} 193)">',
        '      <animateTransform attributeName="transform" type="translate"',
        f'        values="{left} 193; {left + len(weeks) * step_x - 24} 193"',
        '        dur="24s" calcMode="spline" keyTimes="0;1"',
        '        keySplines=".42 0 .58 1" repeatCount="indefinite"/>',
        '      <ellipse cx="0" cy="2" rx="5" ry="7" fill="#ff6268"/>',
        '      <ellipse cx="0" cy="-8" rx="4" ry="4" fill="#ff6268"/>',
        '      <path d="M-4-5 L-14-13 M-5 0 L-17 1 M-5 5 L-14 13 M4-5 L14-13 M5 0 L17 1 M5 5 L14 13"',
        '            fill="none" stroke="#ff6268" stroke-width="1.8" stroke-linecap="round"/>',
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
    to_date = args.to_date or today.isoformat()
    if args.from_date:
        from_date = args.from_date
    else:
        try:
            from_date = today.replace(year=today.year - 1).isoformat()
        except ValueError:
            from_date = today.replace(year=today.year - 1, month=2, day=28).isoformat()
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
