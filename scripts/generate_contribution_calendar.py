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

COLORS = {
    "NONE": "#293950",
    "FIRST_QUARTILE": "#578bc8",
    "SECOND_QUARTILE": "#83d9fd",
    "THIRD_QUARTILE": "#ffb369",
    "FOURTH_QUARTILE": "#ffedb9",
}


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

    tiles, months = [], []
    for index, (count, level) in enumerate(days, start=first_weekday):
        week, weekday = divmod(index, 7)
        x, y = 86 + 18.75 * week, 99 + 18 * weekday
        if start is not None:
            date = start + timedelta(days=index - first_weekday)
            if date.day == 1 and week <= 50:
                months.append(f'<text x="{x:g}" y="86">{date:%b}</text>')
        color = COLORS[level] if count else COLORS["NONE"]
        opacity = 1 if count else 0.78
        tiles.append(f'<rect x="{x:g}" y="{y}" width="15.5" height="15" rx="2.5" fill="{color}" opacity="{opacity}"/>')
        if count and count == peak:
            tiles.append(f'<circle class="pulse" cx="{x+7.75:g}" cy="{y+7.5}" r="18" fill="url(#halo)"/>')

    metrics = [
        ("Current streak", f"{current} day{'s' if current != 1 else ''}"),
        ("Best streak", f"{best} day{'s' if best != 1 else ''}"),
        ("Daily high", str(peak)),
        ("Daily average", f"{average:.2f}"),
    ]
    stats = "".join(
        f'<g transform="translate({149 + index * 274} 0)">'
        f'<text font-size="31" font-weight="600" y="413">{value}</text>'
        f'<text class="detail" y="442">{label}</text></g>'
        for index, (label, value) in enumerate(metrics)
    )
    legend = "".join(
        f'<rect x="{914 + i * 20}" y="32" width="16" height="16" rx="3" fill="{color}"/>'
        for i, color in enumerate(COLORS.values())
    )
    body = f'''
    <metadata>Earth Day, Night and Clouds by Solar System Scope, https://www.solarsystemscope.com/textures/
    CC BY 4.0 https://creativecommons.org/licenses/by/4.0/ · projected, relit and composited.</metadata>
    <defs>
      <style>
        .satellite{{animation:pass 24s linear infinite}}
        @keyframes pass{{
          0%{{transform:rotate(-26deg);opacity:0}}
          18%{{opacity:.94}}
          46%{{opacity:.42}}
          80%{{opacity:1}}
          100%{{transform:rotate(27deg);opacity:0}}
        }}
        @media(prefers-reduced-motion:reduce){{.satellite{{animation:none}}}}
      </style>
      <linearGradient id="shade" x2="0" y2="1">
        <stop stop-color="#02060f" stop-opacity="0"/><stop offset=".56" stop-color="#02060f" stop-opacity=".54"/>
        <stop offset="1" stop-color="#02060f" stop-opacity=".9"/>
      </linearGradient>
      <linearGradient id="night" x2="0" y2="1">
        <stop stop-color="#060c18" stop-opacity=".15"/><stop offset=".72" stop-color="#060c18" stop-opacity=".48"/>
        <stop offset="1" stop-color="#060c18" stop-opacity="0"/>
      </linearGradient>
    </defs>
    <rect width="1120" height="264" fill="url(#night)"/>
    <rect y="333" width="1120" height="137" fill="url(#shade)"/>
    <text class="heading" x="34" y="50">{sum(counts):,} contributions<tspan class="detail" dx="18" font-weight="400">Past year</tspan></text>
    <text class="detail" x="900" y="47" text-anchor="end">Less</text>
    {legend}
    <text class="detail" x="1023" y="47">More</text>
    <g class="detail">{''.join(months)}
      <text x="29" y="131">Mon</text><text x="29" y="167">Wed</text><text x="29" y="203">Fri</text>
    </g>
    {''.join(tiles)}
    <g transform="translate(605 1807)">
      <g class="satellite">
        <circle cy="-1567" r="7" fill="url(#halo)"/>
        <circle cy="-1567" r="1.9" fill="white"/>
      </g>
    </g>
    <g class="pulse">
      <ellipse cx="417" cy="277" rx="186" ry="5" fill="url(#halo)"/>
      <ellipse cx="417" cy="277" rx="81" ry="49" fill="url(#halo)" opacity=".68"/>
    </g>
    <g text-anchor="middle">{stats}</g>'''
    return panel("Contributions", f"{html.escape(username)} · GitHub contributions over the past year",
                 "horizon", 470, body)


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
