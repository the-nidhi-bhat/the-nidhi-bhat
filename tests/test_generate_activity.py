import sys
import unittest
import urllib.error
from unittest.mock import patch
import xml.etree.ElementTree as ET
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts.generate_activity import (
    color_for_count,
    fetch_contributions,
    flatten_calendar,
    generate_svg,
    validate_calendar,
)


def fixture_calendar() -> dict:
    days = []
    start = date(2023, 12, 31)
    for index in range(366):
        day = start + timedelta(days=index)
        count = [0, 1, 3, 7][index % 4]
        days.append({"date": day.isoformat(), "contributionCount": count})
    return {
        "totalContributions": sum(day["contributionCount"] for day in days),
        "weeks": [
            {"contributionDays": days[index:index + 7]}
            for index in range(0, len(days), 7)
        ],
    }


class ActivityGeneratorTests(unittest.TestCase):
    def test_total_matches_daily_counts(self):
        calendar = fixture_calendar()
        validate_calendar(calendar)
        self.assertEqual(
            calendar["totalContributions"],
            sum(day["contributionCount"] for day in flatten_calendar(calendar)),
        )

    def test_leap_year_and_month_boundaries_are_valid(self):
        calendar = fixture_calendar()
        dates = [day["date"] for day in flatten_calendar(calendar)]
        self.assertIn("2024-02-29", dates)
        self.assertIn("2024-01-31", dates)
        self.assertIn("2024-03-01", dates)

    def test_empty_contribution_days_use_zero_color(self):
        self.assertEqual(color_for_count(0), "#212a36")

    def test_svg_escaping_and_spider_animation(self):
        calendar = fixture_calendar()
        svg = generate_svg(calendar, "2026-12-19 & verified")
        ET.fromstring(svg)
        self.assertIn("animateTransform", svg)
        self.assertIn("Animated crimson spider", svg)
        self.assertIn("2026-12-19 &amp; verified", svg)

    def test_api_http_failure_is_reported(self):
        with patch(
            "scripts.generate_activity.urllib.request.urlopen",
            side_effect=urllib.error.HTTPError(
                "https://api.github.com/graphql",
                403,
                "Forbidden",
                {},
                None,
            ),
        ):
            with self.assertRaisesRegex(RuntimeError, "HTTP 403"):
                fetch_contributions("token", "the-nidhi-bhat", "2025-12-19", "2026-12-19")

    def test_deterministic_output(self):
        calendar = fixture_calendar()
        self.assertEqual(
            generate_svg(calendar, "2026-12-19"),
            generate_svg(calendar, "2026-12-19"),
        )

    def test_missing_day(self):
        calendar = fixture_calendar()
        calendar["weeks"][0]["contributionDays"].pop(0)
        calendar["weeks"][1]["contributionDays"].pop(1)
        with self.assertRaisesRegex(RuntimeError, "consecutive"):
            validate_calendar(calendar)

    def test_wrong_week_boundary(self):
        calendar = fixture_calendar()
        calendar["weeks"][1]["contributionDays"].insert(0, calendar["weeks"][0]["contributionDays"].pop())
        with self.assertRaisesRegex(RuntimeError, "Sunday"):
            validate_calendar(calendar)

    def test_duplicate_dates_are_rejected(self):
        calendar = fixture_calendar()
        calendar["weeks"][1]["contributionDays"].append(
            calendar["weeks"][0]["contributionDays"][0]
        )
        with self.assertRaises(RuntimeError):
            validate_calendar(calendar)

    def test_total_mismatch_is_rejected(self):
        calendar = fixture_calendar()
        calendar["totalContributions"] += 1
        with self.assertRaisesRegex(RuntimeError, "does not match"):
            validate_calendar(calendar)


if __name__ == "__main__":
    unittest.main()
