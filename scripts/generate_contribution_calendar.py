#!/usr/bin/env python3
"""Generate the past year of GitHub contributions above Earth’s horizon."""

from __future__ import annotations

import argparse
import html
import json
import os
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.request import Request, urlopen

from space_theme import panel


QUERY = """
query($login: String!, $from: DateTime!, $to: DateTime!) {
  user(login: $login) {
    contributionsCollection(from: $from, to: $to) {
      contributionCalendar {
        weeks { contributionDays { date contributionCount contributionLevel } }
      }
    }
  }
}
"""


def tower(count: int, peak: int) -> str:
    if not count:
        return '<use href="#foundation"/>'

    height = round(122 * count / peak, 2)
    color = "#ffc079" if count == peak else "#72dafa" if count * 2 >= peak else "#759ff3"
    beacon = '<circle class="pulse" cy="-2" r="22" fill="url(#halo)"/>' if count == peak else ""
    return f'''<g fill="{color}">
      <use href="#foundation"/>
      <rect x="-8" y="{-height}" width="11.5" height="{height}"/>
      <rect x="-8" y="{-height}" width="11.5" height="{height}" fill="url(#glass)"/>
      <rect x="-7" y="{-height}" width="9" height="{height}" fill="url(#windows)"/>
      <path d="M3.5 0l5-3.5v-{height}l-5 3.5Z"/>
      <path d="M3.5 0l5-3.5v-{height}l-5 3.5Z" fill="url(#shadow)"/>
      <g transform="translate(0 {-height})">
        <path d="M-8 0l5-3.5H8.5L3.5 0Z" stroke="#f2faff" stroke-opacity=".7" stroke-width=".65"/>
        <path d="M-8 0H3.5L8.5-3.5" fill="none" stroke="#fff" stroke-width="1.2"/>
        {beacon}
      </g>
    </g>'''


def contribution_days(username: str, token: str, start: datetime, end: datetime) -> dict[str, tuple[int, str]]:
    request = Request(
        "https://api.github.com/graphql",
        data=json.dumps({
            "query": QUERY,
            "variables": {"login": username, "from": start.isoformat(), "to": end.isoformat()},
        }).encode("utf-8"),
        headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
    )
    with urlopen(request, timeout=30) as response:
        result = json.load(response)
    if result.get("errors"):
        raise RuntimeError(result["errors"][0]["message"])

    weeks = result["data"]["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]
    return {
        day["date"]: (day["contributionCount"], day["contributionLevel"])
        for week in weeks
        for day in week["contributionDays"]
    }


def render_svg(username: str, days: list[tuple[int, str]], first_weekday: int, start: datetime | None = None) -> str:
    counts = [count for count, _ in days]
    peak = max(counts)
    current = best = 0
    for count in counts:
        current = current + 1 if count else 0
        best = max(best, current)
    average = sum(counts) / len(counts)

    # Keep partial weeks at both ends of GitHub’s Sunday-based calendar.
    weeks = [0] * ((first_weekday + len(days) + 6) // 7)
    months = []
    for offset, count in enumerate(counts):
        week = (first_weekday + offset) // 7
        weeks[week] += count
        if start is not None:
            date = start + timedelta(days=offset)
            if date.day == 1:
                months.append(f'<text x="{46 + week * 19.75:g}" y="252">{date:%b}</text>')

    weekly_peak = max(weeks)
    skyline = []
    for week, count in enumerate(weeks):
        dates = ""
        if start is not None:
            first = max(0, week * 7 - first_weekday)
            last = min(len(days) - 1, week * 7 - first_weekday + 6)
            dates = f"{start + timedelta(days=first):%Y-%m-%d} – {start + timedelta(days=last):%Y-%m-%d} · "
        skyline.append(
            f'<g class="week" transform="translate({46 + week * 19.75:g} 220)">'
            f'<title>{dates}{count} contribution{"s" if count != 1 else ""}</title>'
            f'{tower(count, weekly_peak)}</g>'
        )

    metrics = [
        ("Current streak", f"{current} day{'s' if current != 1 else ''}"),
        ("Best streak", f"{best} day{'s' if best != 1 else ''}"),
        ("Daily high", str(peak)),
        ("Daily average", f"{average:.2f}"),
    ]
    stats = "".join(
        f'<g transform="translate({149 + index * 274} 0)">'
        f'<text font-size="31" font-weight="600" y="473">{value}</text>'
        f'<text class="detail" y="503">{label}</text></g>'
        for index, (label, value) in enumerate(metrics)
    )
    body = f'''
    <defs>
      <g id="foundation">
        <path d="M-8 0l5-3.5H8.5L3.5 0Z" fill="#486485"/>
        <path d="M-8 0H3.5L8.5-3.5v4L3.5 4H-8Z" fill="#1f344e"/>
        <path d="M-8 0H3.5" stroke="#8aaace" stroke-opacity=".65"/>
      </g>
      <linearGradient id="glass" x2="0" y2="1">
        <stop stop-color="white" stop-opacity=".54"/><stop offset=".19" stop-color="white" stop-opacity="0"/>
        <stop offset=".67" stop-color="#092345" stop-opacity=".32"/><stop offset="1" stop-color="#04102c" stop-opacity=".71"/>
      </linearGradient>
      <linearGradient id="shadow" x2="0" y2="1">
        <stop stop-color="#12234b" stop-opacity=".34"/><stop offset="1" stop-color="#070e28" stop-opacity=".9"/>
      </linearGradient>
      <pattern id="windows" width="3.6" height="5.2" patternUnits="userSpaceOnUse">
        <path d="M1 1v2" stroke="#f1faff" stroke-width="1.25" stroke-opacity=".44"/>
      </pattern>
      <linearGradient id="shade" x2="0" y2="1">
        <stop stop-color="#02060f" stop-opacity="0"/><stop offset=".58" stop-color="#02060f" stop-opacity=".64"/>
        <stop offset="1" stop-color="#02060f" stop-opacity=".9"/>
      </linearGradient>
    </defs>
    <rect y="392" width="1120" height="136" fill="url(#shade)"/>
    <text class="heading" x="34" y="50">{sum(counts):,} contributions<tspan class="detail" dx="18" font-weight="400">Past year</tspan></text>
    <text class="detail" x="1081" y="47" text-anchor="end">Peak week<tspan dx="12" font-weight="600" font-size="24">{weekly_peak}</tspan></text>
    <path d="M38 94H1081M38 156H1081" stroke="#7fabe0" stroke-opacity=".14" stroke-dasharray="2 6"/>
    <path d="M38 221H1081" stroke="#8fc0ff" stroke-opacity=".54"/>
    {''.join(skyline)}
    <g class="detail" text-anchor="middle">{''.join(months)}</g>
    <g text-anchor="middle">{stats}</g>'''
    return panel("Contributions", f"{html.escape(username)} · Weekly GitHub contributions over the past year and daily streaks",
                 "orbit.svg", 528, body)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--username", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()

    end = datetime.now(timezone.utc)
    start = end.replace(hour=0, minute=0, second=0, microsecond=0) - timedelta(days=364)
    calendar = contribution_days(args.username, os.environ["GITHUB_TOKEN"], start, end)
    days = [calendar.get((start.date() + timedelta(days=index)).isoformat(), (0, "NONE")) for index in range(365)]
    first_weekday = (start.weekday() + 1) % 7

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(render_svg(args.username, days, first_weekday, start), encoding="utf-8")


if __name__ == "__main__":
    main()
