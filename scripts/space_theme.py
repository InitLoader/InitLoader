"""Embed local scene artwork so GitHub can render each chart as a standalone image."""

from base64 import b64encode
from pathlib import Path


def panel(title: str, description: str, scene: str, height: int, body: str) -> str:
    path = Path(__file__).resolve().parents[1] / "assets" / "scenes" / f"{scene}.jpg"
    backdrop = b64encode(path.read_bytes()).decode("ascii")
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="1120" height="{height}" viewBox="0 0 1120 {height}" role="img" aria-labelledby="title desc">
  <title id="title">{title}</title>
  <desc id="desc">{description}</desc>
  <defs>
    <clipPath id="bounds"><rect width="1120" height="{height}" rx="12"/></clipPath>
    <radialGradient id="halo">
      <stop stop-color="#fffbe9"/><stop offset=".21" stop-color="#ffd39a" stop-opacity=".62"/>
      <stop offset="1" stop-color="#ffa464" stop-opacity="0"/>
    </radialGradient>
    <style>
      text{{font-family:"Segoe UI",Arial,sans-serif;fill:#f1f6ff;font-variant-numeric:tabular-nums}}
      .heading{{font-size:32px;font-weight:600;letter-spacing:.2px}}
      .detail{{font-size:20px;fill:#c0cde0}}
      .label{{font-size:24px;font-weight:550}}
      .value{{font-size:24px;fill:#d3e0f2;text-anchor:end}}
      .pulse{{animation:shine 5s ease-in-out infinite alternate}}
      .orbit{{animation:turn 26s linear infinite}}
      @keyframes shine{{from{{opacity:.12}}to{{opacity:.89}}}}
      @keyframes turn{{to{{transform:rotate(360deg)}}}}
      @media(prefers-reduced-motion:reduce){{.pulse,.orbit{{animation:none}}}}
    </style>
  </defs>
  <g clip-path="url(#bounds)">
    <image width="1120" height="{height}" href="data:image/jpeg;base64,{backdrop}"/>
    {body}
  </g>
</svg>'''
