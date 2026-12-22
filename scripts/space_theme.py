"""Embed local scene artwork so GitHub can render each chart as a standalone image."""

import re
from base64 import b64encode
from pathlib import Path


SCENES = Path(__file__).resolve().parents[1] / "assets" / "scenes"


def artwork(scene: str, height: int) -> str:
    def jpeg(name: str) -> str:
        return "data:image/jpeg;base64," + b64encode((SCENES / name).read_bytes()).decode("ascii")

    if scene.endswith(".svg"):
        layers = (SCENES / scene).read_text(encoding="utf-8")
        return re.sub(r'href="([\w-]+\.jpg)"', lambda m: f'href="{jpeg(m[1])}"', layers)
    return f'<image width="1120" height="{height}" href="{jpeg(scene + ".jpg")}"/>'


def panel(title: str, description: str, scene: str, height: int, body: str) -> str:
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="1120" height="{height}" viewBox="0 0 1120 {height}" role="img" aria-labelledby="title desc">
  <title id="title">{title}</title>
  <desc id="desc">{description}</desc>
  <defs>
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
      @media(prefers-color-scheme:light){{
        .paper{{display:inline}}
        .readout text,.readout .detail{{fill:#23324b}}
        .readout .planet text{{fill:#f1f6ff}}
      }}
    </style>
  </defs>
  {artwork(scene, height)}
  <g class="readout">
    {body}
  </g>
</svg>'''
