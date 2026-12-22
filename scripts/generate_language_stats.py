#!/usr/bin/env python3
"""Generate an animated SVG language overview from public GitHub repositories."""

from __future__ import annotations

import argparse
import hashlib
import html
import json
import os
from datetime import datetime, timezone
from math import tau
from pathlib import Path
from urllib.parse import quote
from urllib.request import Request, urlopen

from space_theme import panel


COLORS = {
    "Assembly": "#E2AA8C",
    "Batchfile": "#C9E9A3",
    "C": "#73BDFF",
    "C#": "#D097FF",
    "C++": "#9F93FF",
    "CMake": "#F59C8F",
    "CSS": "#A9A7FF",
    "HTML": "#F5899C",
    "Java": "#FFC183",
    "JavaScript": "#F7DC83",
    "Pascal": "#D7E788",
    "PowerShell": "#80BCFF",
    "Python": "#62DACC",
    "Shell": "#8FE3A8",
    "Yacc": "#E399CC",
    "Other": "#9CADC9",
}


def github_json(url: str, token: str | None) -> object:
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "InitLoader-profile-visuals",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    if token:
        headers["Authorization"] = f"Bearer {token}"
    with urlopen(Request(url, headers=headers), timeout=30) as response:
        return json.load(response)


def repository_languages(username: str, token: str | None, include_forks: bool) -> tuple[dict[str, int], int]:
    totals: dict[str, int] = {}
    repository_count = 0
    page = 1
    while True:
        url = f"https://api.github.com/users/{quote(username)}/repos?type=owner&per_page=100&page={page}"
        repositories = github_json(url, token)
        if not isinstance(repositories, list) or not repositories:
            break
        for repository in repositories:
            if not isinstance(repository, dict) or repository.get("archived"):
                continue
            if repository.get("fork") and not include_forks:
                continue
            languages = github_json(str(repository["languages_url"]), token)
            if not isinstance(languages, dict) or not languages:
                continue
            repository_count += 1
            for language, byte_count in languages.items():
                totals[str(language)] = totals.get(str(language), 0) + int(byte_count)
        if len(repositories) < 100:
            break
        page += 1
    return totals, repository_count


def language_color(language: str) -> str:
    if language in COLORS:
        return COLORS[language]
    hue = int(hashlib.sha1(language.encode("utf-8")).hexdigest()[:4], 16) % 360
    return f"hsl({hue} 62% 58%)"


def format_size(byte_count: int) -> str:
    value = float(byte_count)
    for unit in ("B", "KB", "MB", "GB"):
        if value < 1024 or unit == "GB":
            return f"{value:.1f} {unit}"
        value /= 1024
    return f"{byte_count} B"


def render_svg(username: str, totals: dict[str, int], repository_count: int, include_forks: bool) -> str:
    total_bytes = sum(totals.values())
    if not total_bytes:
        raise RuntimeError("No language data was returned by GitHub")

    ranked = sorted(totals.items(), key=lambda item: item[1], reverse=True)
    visible = ranked[:9]
    remainder = sum(value for _, value in ranked[9:])
    if remainder:
        visible.append(("Other", remainder))

    circumference = tau * 111
    offset = 0.0
    segments, entries = [], []
    for index, (language, byte_count) in enumerate(visible):
        fraction = byte_count / total_bytes
        color = language_color(language)
        segments.append(
            f'<circle r="111" stroke="{color}" stroke-dasharray="{circumference * fraction:.3f} {circumference:.3f}" '
            f'stroke-dashoffset="{-offset:.3f}"/>'
        )
        offset += circumference * fraction

        column, row = divmod(index, 5)
        x, y = 353 + column * 389, 100 + row * 45
        entries.append(
            f'<g transform="translate({x} {y})">'
            f'<circle cy="-8" r="7" fill="{color}"/>'
            f'<text class="label" x="21">{html.escape(language)}</text>'
            f'<text class="value" x="330">{fraction:.2%}</text></g>'
        )

    forks = "forks included" if include_forks else "forks excluded"
    generated = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    detail = f"{repository_count} repositories · {forks} · {generated}"
    body = f'''
    <text class="heading" x="345" y="51">Languages</text>
    <text class="detail" x="1072" y="49" text-anchor="end">{detail}</text>
    <g class="planet" transform="translate(164 157)">
      <circle r="111" stroke="#090c16" stroke-width="17" stroke-opacity=".72" fill="none"/>
      <g transform="rotate(-90)" fill="none" stroke-width="11">{''.join(segments)}</g>
      <g class="orbit">
        <circle cx="125" r="14" fill="url(#halo)"/>
        <circle cx="125" r="3.3" fill="#fff6e0"/>
      </g>
      <circle class="pulse" cx="49" cy="-76" r="32" fill="url(#halo)"/>
      <g text-anchor="middle">
        <text y="1" font-size="27" font-weight="600">{format_size(total_bytes)}</text>
        <text y="29" class="detail">File size</text>
      </g>
    </g>
    {''.join(entries)}'''
    return panel("Languages", f"{html.escape(username)} · GitHub Linguist · Public repositories by file size",
                 "nebula.svg", 314, body)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--username", required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--include-forks", action="store_true")
    args = parser.parse_args()

    totals, repository_count = repository_languages(
        args.username,
        os.environ.get("GITHUB_TOKEN"),
        args.include_forks,
    )
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        render_svg(args.username, totals, repository_count, args.include_forks),
        encoding="utf-8",
    )


if __name__ == "__main__":
    main()
