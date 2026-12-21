"""Shared artwork for the two self-contained profile charts."""

from random import Random


def panel(title: str, description: str, height: int, detail: str, body: str) -> str:
    rng = Random(height)
    stars = "".join(
        f'M{rng.randrange(9, 1111)} {rng.randrange(9, height - 9)}h.1'
        for _ in range(165)
    )
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="1120" height="{height}" viewBox="0 0 1120 {height}" role="img" aria-labelledby="title desc">
  <title id="title">{title}</title>
  <desc id="desc">{description}</desc>
  <defs>
    <radialGradient id="sky" cx="8%" cy="92%" r="105%">
      <stop stop-color="#17264a"/><stop offset=".44" stop-color="#0d172e"/><stop offset="1" stop-color="#080d1c"/>
    </radialGradient>
    <radialGradient id="dusk">
      <stop stop-color="#8861cf" stop-opacity=".2"/><stop offset="1" stop-color="#62449b" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="halo">
      <stop stop-color="#fff1cb"/><stop offset=".2" stop-color="#ffbf81" stop-opacity=".75"/><stop offset="1" stop-color="#ffa465" stop-opacity="0"/>
    </radialGradient>
    <clipPath id="bounds"><rect width="1120" height="{height}" rx="20"/></clipPath>
    <style>
      text{{font-family:"Segoe UI",Arial,sans-serif;fill:#ebf3ff;font-variant-numeric:tabular-nums}}
      .heading{{font-size:32px;font-weight:650;letter-spacing:-.6px}}
      .detail{{fill:#aabdd9;font-size:20px}}
      .label{{font-size:24px;font-weight:550}}
      .value{{font-size:24px;fill:#c3d4ee;text-anchor:end}}
      .pulse{{animation:shimmer 4s ease-in-out infinite alternate}}
      .orbit{{animation:spin 21s linear infinite}}
      .comet{{animation:flight 11s ease-in-out infinite}}
      @keyframes shimmer{{from{{opacity:.38}}to{{opacity:1}}}}
      @keyframes spin{{to{{transform:rotate(360deg)}}}}
      @keyframes flight{{0%,15%{{opacity:0;transform:translate(0,0)}}22%{{opacity:1}}37%,100%{{opacity:0;transform:translate(334px,-48px)}}}}
      @media(prefers-reduced-motion:reduce){{.pulse,.orbit,.comet{{animation:none}}}}
    </style>
  </defs>
  <g clip-path="url(#bounds)">
    <rect width="1120" height="{height}" fill="url(#sky)"/>
    <ellipse cx="1012" cy="25" rx="402" ry="202" fill="url(#dusk)"/>
    <path d="{stars}" stroke="#a7c8fc" stroke-opacity=".35" stroke-width="1.8" stroke-linecap="round"/>
    <g class="pulse" fill="#ffda9e">
      <circle cx="49" cy="43" r="23" fill="url(#halo)" opacity=".34"/>
      <path d="M49 25Q50 42 64 43Q50 44 49 61Q48 44 34 43Q48 42 49 25"/>
      <path d="M61 24v10m-5-5h10" stroke="#fff0d9" stroke-width="1.7" stroke-linecap="round"/>
    </g>
    <text class="heading" x="80" y="54">{title}</text>
    <text class="detail" x="1076" y="51" text-anchor="end">{detail}</text>
    {body}
  </g>
  <rect x=".75" y=".75" width="1118.5" height="{height - 1.5}" rx="19.25" fill="none" stroke="#344564" stroke-opacity=".75" stroke-width="1.5"/>
</svg>'''
