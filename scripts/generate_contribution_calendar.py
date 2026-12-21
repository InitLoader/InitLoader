#!/usr/bin/env python3
"""Generate an isometric SVG from the GitHub contribution calendar."""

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
    "FIRST_QUARTILE": ("#638bce", "#3e569a", "#293e79"),
    "SECOND_QUARTILE": ("#8ecfff", "#4a8bdb", "#375aa7"),
    "THIRD_QUARTILE": ("#c1a4ff", "#8765d6", "#6048a2"),
    "FOURTH_QUARTILE": ("#ffda9d", "#f49c60", "#ad5d45"),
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
        x = 115 + 18 * week - 9 * weekday
        y = 131 + 2 * week + 11 * weekday
        if start is not None:
            date = start + timedelta(days=index - first_weekday)
            if date.day == 1 and date.month % 2 and 1 <= week <= 51:
                months.append(f'<text x="{62 + 18 * week}" y="{232 + 2 * week}">{date:%b}</text>')
        height = max(4, round(53 * count / peak)) if count else 0
        top = y - height
        if height:
            fill, left, right = COLORS[level]
            tiles.append(
                f'<path fill="{left}" d="M{x - 9} {top + 11}l18 2v{height}l-18 -2Z"/>'
                f'<path fill="{right}" d="M{x + 9} {top + 13}l9 -11v{height}l-9 11Z"/>'
            )
        else:
            fill = "#253858"
        tiles.append(f'<path fill="{fill}" d="M{x} {top}l18 2-9 11-18 -2Z"/>')
        if count == peak and peak:
            tiles.append(f'<circle class="pulse" cx="{x + 5}" cy="{top + 6}" r="23" fill="url(#halo)" stroke="none"/>')

    metrics = [
        ("Current streak", f"{current} day{'s' if current != 1 else ''}"),
        ("Best streak", f"{best} day{'s' if best != 1 else ''}"),
        ("Daily high", str(peak)),
        ("Daily average", f"{average:.2f}"),
    ]
    stats = "".join(
        f'<g transform="translate({158 + index * 268} 0)">'
        f'<text font-size="29" font-weight="650" y="367">{value}</text>'
        f'<text class="detail" y="395">{label}</text></g>'
        for index, (label, value) in enumerate(metrics)
    )
    body = f'''
    <defs>
      <linearGradient id="tail">
        <stop stop-color="#87baff" stop-opacity="0"/><stop offset="1" stop-color="#fff1d6"/>
      </linearGradient>
    </defs>
    <g fill="none" stroke="#6888be" stroke-opacity=".28">
      <path d="M565 125L639 96L715 113L796 85L851 137L966 116L1049 153"/>
      <path d="M715 113L763 143L851 137"/>
    </g>
    <path d="M565 125h.1M715 113h.1M851 137h.1M1049 153h.1" stroke="#96b3e3" stroke-width="4" stroke-linecap="round"/>
    <path class="pulse" d="M639 96h.1M796 85h.1M763 143h.1M966 116h.1" stroke="#ffe3b6" stroke-width="5" stroke-linecap="round"/>
    <g class="comet">
      <path d="M388 126l136 -20" stroke="url(#tail)" stroke-width="2"/>
      <circle cx="524" cy="106" r="11" fill="url(#halo)"/><circle cx="524" cy="106" r="2.4" fill="white"/>
    </g>
    <g stroke="#0e172a" stroke-width=".85" stroke-linejoin="round">{''.join(tiles)}</g>
    <g class="detail" text-anchor="middle">{''.join(months)}</g>
    <path d="M292 344v54M560 344v54M828 344v54" stroke="#394663"/>
    <g text-anchor="middle">{stats}</g>'''
    return panel("Contributions", f"{html.escape(username)} · Taller blocks show days with more contributions",
                 418, f"{sum(counts):,} contributions · Past year", body)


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
