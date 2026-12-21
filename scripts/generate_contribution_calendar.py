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
    "NONE": ("#273954", "#182842", "#101b31"),
    "FIRST_QUARTILE": ("#84b7fb", "#4a80c8", "#2d5593"),
    "SECOND_QUARTILE": ("#aff0ff", "#63c4eb", "#357baa"),
    "THIRD_QUARTILE": ("#ffcc8d", "#eb8b51", "#a14e36"),
    "FOURTH_QUARTILE": ("#fff3ce", "#ffbc61", "#c77336"),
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
        x, y = 112 + 18.3 * week - 6.7 * weekday, 126 + .68 * week + 12.05 * weekday
        if start is not None:
            date = start + timedelta(days=index - first_weekday)
            if date.day == 1:
                months.append(f'<text x="{110 + 18.3 * week:g}" y="80">{date:%b}</text>')

        top, front, right = COLORS[level if count else "NONE"]
        height = 4 + round(30 * count / peak) if count else 0
        tiles.append(f'<g transform="translate({x:g} {y:g})">')
        if height:
            tiles.append(
                f'<path fill="{front}" d="M-6 12.05l17.4 .65v-{height}l-17.4 -.65Z"/>'
                f'<path fill="{right}" d="M11.4 12.7l6.4 -11.6v-{height}l-6.4 11.6Z"/>'
            )
        tiles.append(f'<use href="#tile" y="{-height}" fill="{top}"/>')
        if count and count == peak:
            tiles.append(f'<circle class="pulse" cx="6" cy="{6 - height}" r="18" fill="url(#halo)" stroke="none"/>')
        tiles.append('</g>')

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
    legend = "".join(
        f'<rect x="{914 + i * 20}" y="32" width="16" height="16" rx="3" fill="{color}"/>'
        for i, (color, _, _) in enumerate(COLORS.values())
    )
    body = f'''
    <defs>
      <path id="tile" d="M.4 .45l17.4 .65-6.4 11.6-17.4-.65Z"/>
      <linearGradient id="shade" x2="0" y2="1">
        <stop stop-color="#02060f" stop-opacity="0"/><stop offset=".58" stop-color="#02060f" stop-opacity=".64"/>
        <stop offset="1" stop-color="#02060f" stop-opacity=".9"/>
      </linearGradient>
    </defs>
    <rect y="392" width="1120" height="136" fill="url(#shade)"/>
    <text class="heading" x="34" y="50">{sum(counts):,} contributions<tspan class="detail" dx="18" font-weight="400">Past year</tspan></text>
    <text class="detail" x="900" y="47" text-anchor="end">Less</text>
    {legend}
    <text class="detail" x="1023" y="47">More</text>
    <g class="detail">{''.join(months)}
      <text x="49" y="151">Mon</text><text x="36" y="175">Wed</text><text x="23" y="199">Fri</text>
    </g>
    <g stroke="#080f20" stroke-width=".75" stroke-linejoin="round">{''.join(tiles)}</g>
    <g text-anchor="middle">{stats}</g>'''
    return panel("Contributions", f"{html.escape(username)} · GitHub contributions over the past year",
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
