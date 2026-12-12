#!/usr/bin/env python3
"""Self-contained animated SVG banner generator and quality-gate verifier.

Designed for CI pipelines, local builds, and AI/MCP tool harnesses to produce
GitHub-CSP-safe, accessible, <=30 KB animated SVG profile banners from JSON
theme tokens.
"""

from __future__ import annotations

import argparse
import html
import json
import random
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

REQUIRED_LAYERS = (
    "sky",
    "stars",
    "aurora",
    "mountains",
    "snow-plain",
    "campsite",
    "tux",
    "snowfall",
)

DEFAULT_MAX_BYTES = 30720
HEX_RE = re.compile(r"^#[0-9a-fA-F]{6}$")


def _validate_theme(theme: dict) -> None:
    """Validate required fields and hex colors in a theme configuration."""
    for key in ("name", "ariaLabel", "canvas", "palette", "particles"):
        if key not in theme:
            raise ValueError(f"Missing required top-level key: '{key}'")

    palette = theme["palette"]
    for section in ("sky", "aurora", "mountains", "snow", "tent", "fire", "tux"):
        if section not in palette:
            raise ValueError(f"Missing palette section: '{section}'")
        for token, value in palette[section].items():
            if not isinstance(value, str) or not HEX_RE.match(value):
                raise ValueError(
                    f"Invalid hex color at palette.{section}.{token}: {value!r}"
                )


def _generate_stars(seed: int, count: int) -> str:
    """Generate deterministic vector stars and 4-point sparkles in the upper sky."""
    rng = random.Random(seed)
    classes = ("s1", "s2", "s3", "s4")
    lines: list[str] = []

    for idx in range(count):
        cx = rng.randint(24, 878)
        cy = rng.randint(14, 128)
        r = round(rng.uniform(0.8, 1.7), 1)
        cls = classes[idx % len(classes)]
        lines.append(f'      <circle class="star {cls}" cx="{cx}" cy="{cy}" r="{r}"/>')

    # Add two subtle 4-point sparkle accents in the open sky
    lines.append(
        '      <path class="star s2" d="M188 86 L190 91 L195 93 L190 95 L188 100 L186 95 L181 93 L186 91 Z"/>'
    )
    lines.append(
        '      <path class="star s1" d="M588 76 L590 80 L594 82 L590 84 L588 88 L586 84 L582 82 L586 80 Z"/>'
    )
    return "\n".join(lines)


def _generate_snowflakes(seed: int, count: int) -> str:
    """Generate deterministic pre-seeded falling snow circles."""
    rng = random.Random(seed + 1)
    classes = ("flake-a", "flake-b", "flake-c")
    lines: list[str] = []

    for idx in range(count):
        cx = rng.randint(20, 886)
        cy = rng.choice((-6, -8, -10, -12))
        r = round(rng.uniform(1.1, 2.2), 1)
        delay = round(-rng.uniform(0.3, 8.5), 1)
        cls = classes[idx % len(classes)]
        lines.append(
            f'      <circle class="{cls}" cx="{cx}" cy="{cy}" r="{r}" style="animation-delay: {delay}s"/>'
        )
    return "\n".join(lines)


def render_svg(theme: dict) -> str:
    """Render a complete, self-contained animated SVG from validated theme tokens."""
    _validate_theme(theme)

    canvas = theme["canvas"]
    width = int(canvas["width"])
    height = int(canvas["height"])
    rx = int(canvas["rx"])
    aria_label = html.escape(str(theme["ariaLabel"]), quote=True)

    p = theme["palette"]
    sky = p["sky"]
    aurora = p["aurora"]
    mtn = p["mountains"]
    snow = p["snow"]
    tent = p["tent"]
    fire = p["fire"]
    tux = p["tux"]

    particles = theme["particles"]
    seed = int(particles["seed"])
    stars_markup = _generate_stars(seed, int(particles["starCount"]))
    snow_markup = _generate_snowflakes(seed, int(particles["snowCount"]))

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 900 260" width="{width}" height="{height}" role="img" aria-label="{aria_label}">
  <defs>
    <clipPath id="card-clip">
      <rect width="900" height="260" rx="{rx}"/>
    </clipPath>

    <linearGradient id="sky-grad" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="{sky['top']}"/>
      <stop offset="55%" stop-color="{sky['mid']}"/>
      <stop offset="100%" stop-color="{sky['bottom']}"/>
    </linearGradient>

    <linearGradient id="aurora-g1" x1="0" y1="0" x2="1" y2="0.25">
      <stop offset="0%" stop-color="{aurora['primary']}" stop-opacity="0"/>
      <stop offset="22%" stop-color="{aurora['primary']}" stop-opacity="0.72"/>
      <stop offset="52%" stop-color="{aurora['secondary']}" stop-opacity="0.78"/>
      <stop offset="82%" stop-color="{aurora['tertiary']}" stop-opacity="0.58"/>
      <stop offset="100%" stop-color="{aurora['tertiary']}" stop-opacity="0"/>
    </linearGradient>

    <linearGradient id="aurora-g2" x1="0" y1="0.2" x2="1" y2="0">
      <stop offset="0%" stop-color="{aurora['tertiary']}" stop-opacity="0"/>
      <stop offset="25%" stop-color="{aurora['secondary']}" stop-opacity="0.65"/>
      <stop offset="58%" stop-color="{aurora['primary']}" stop-opacity="0.72"/>
      <stop offset="85%" stop-color="{aurora['secondary']}" stop-opacity="0.45"/>
      <stop offset="100%" stop-color="{aurora['primary']}" stop-opacity="0"/>
    </linearGradient>

    <filter id="aurora-blur" x="-15%" y="-35%" width="130%" height="170%">
      <feGaussianBlur stdDeviation="8"/>
    </filter>

    <filter id="aurora-blur-soft" x="-15%" y="-35%" width="130%" height="170%">
      <feGaussianBlur stdDeviation="14"/>
    </filter>

    <linearGradient id="snow-grad-back" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="{snow['backTop']}"/>
      <stop offset="100%" stop-color="{snow['backBottom']}"/>
    </linearGradient>

    <linearGradient id="snow-grad-front" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="{snow['frontTop']}"/>
      <stop offset="100%" stop-color="{snow['frontBottom']}"/>
    </linearGradient>

    <radialGradient id="tent-glow-grad" cx="0.5" cy="0.7" r="0.65">
      <stop offset="0%" stop-color="{tent['glowCore']}"/>
      <stop offset="45%" stop-color="{tent['glowMid']}"/>
      <stop offset="100%" stop-color="{tent['glowEdge']}"/>
    </radialGradient>

    <radialGradient id="fire-light-grad" cx="0.5" cy="0.5" r="0.5">
      <stop offset="0%" stop-color="{fire['poolCore']}" stop-opacity="0.38"/>
      <stop offset="55%" stop-color="{fire['poolEdge']}" stop-opacity="0.14"/>
      <stop offset="100%" stop-color="{fire['poolEdge']}" stop-opacity="0"/>
    </radialGradient>

    <style><![CDATA[
      .star {{
        transform-box: fill-box;
        transform-origin: center;
      }}
      .s1 {{ animation: twinkle 2.4s ease-in-out infinite alternate; }}
      .s2 {{ animation: twinkle 3.1s ease-in-out 0.7s infinite alternate; }}
      .s3 {{ animation: twinkle 3.8s ease-in-out 1.4s infinite alternate; }}
      .s4 {{ animation: twinkle 2.7s ease-in-out 2.1s infinite alternate; }}

      .aurora-1 {{
        transform-box: fill-box;
        transform-origin: center;
        animation: auroraWaveA 9s ease-in-out infinite alternate;
      }}
      .aurora-2 {{
        transform-box: fill-box;
        transform-origin: center;
        animation: auroraWaveB 11.5s ease-in-out infinite alternate;
      }}

      .tent-glow {{
        animation: tentPulse 2.4s ease-in-out infinite alternate;
      }}
      .fire-pool {{
        transform-box: fill-box;
        transform-origin: center;
        animation: firePool 1.5s ease-in-out infinite alternate;
      }}
      .flame-outer {{
        transform-box: fill-box;
        transform-origin: center bottom;
        animation: flameOuter 1.35s ease-in-out infinite alternate;
      }}
      .flame-mid {{
        transform-box: fill-box;
        transform-origin: center bottom;
        animation: flameMid 1.2s ease-in-out 0.2s infinite alternate;
      }}
      .flame-inner {{
        transform-box: fill-box;
        transform-origin: center bottom;
        animation: flameInner 1.6s ease-in-out 0.4s infinite alternate;
      }}

      .ember-1 {{ animation: emberRise 2.4s ease-out infinite; }}
      .ember-2 {{ animation: emberRise 2.9s ease-out 0.9s infinite; }}
      .ember-3 {{ animation: emberRise 2.1s ease-out 1.5s infinite; }}
      .ember-4 {{ animation: emberRise 3.2s ease-out 0.4s infinite; }}

      .tux-breathe {{
        transform-box: fill-box;
        transform-origin: center bottom;
        animation: tuxBreathe 3.6s ease-in-out infinite alternate;
      }}
      .steam-1 {{ animation: steamRise 2.8s ease-in-out infinite; }}
      .steam-2 {{ animation: steamRise 3.2s ease-in-out 0.9s infinite; }}
      .steam-3 {{ animation: steamRise 2.6s ease-in-out 1.7s infinite; }}

      .flake-a {{ animation: snowA 6.5s linear infinite; }}
      .flake-b {{ animation: snowB 8.2s linear infinite; }}
      .flake-c {{ animation: snowC 9.6s linear infinite; }}

      @keyframes twinkle {{
        0% {{ opacity: 0.25; transform: scale(0.75); }}
        100% {{ opacity: 1; transform: scale(1.18); }}
      }}

      @keyframes auroraWaveA {{
        0% {{ transform: translate(-18px, 3px) scaleY(0.94) skewX(-3deg); opacity: 0.65; }}
        50% {{ transform: translate(10px, -4px) scaleY(1.06) skewX(2deg); opacity: 0.92; }}
        100% {{ transform: translate(26px, 2px) scaleY(0.98) skewX(5deg); opacity: 0.72; }}
      }}

      @keyframes auroraWaveB {{
        0% {{ transform: translate(20px, -2px) scaleY(1.04) skewX(4deg); opacity: 0.55; }}
        50% {{ transform: translate(-8px, 5px) scaleY(0.92) skewX(-2deg); opacity: 0.85; }}
        100% {{ transform: translate(-24px, -3px) scaleY(1.08) skewX(-5deg); opacity: 0.62; }}
      }}

      @keyframes tentPulse {{
        0% {{ opacity: 0.82; }}
        100% {{ opacity: 1; }}
      }}

      @keyframes firePool {{
        0% {{ transform: scale(0.94); opacity: 0.72; }}
        100% {{ transform: scale(1.07); opacity: 1; }}
      }}

      @keyframes flameOuter {{
        0% {{ transform: scale(0.94, 0.92) skewX(-3deg); opacity: 0.9; }}
        50% {{ transform: scale(1.03, 1.07) skewX(2deg); opacity: 1; }}
        100% {{ transform: scale(0.97, 1.02) skewX(4deg); opacity: 0.88; }}
      }}

      @keyframes flameMid {{
        0% {{ transform: scale(1.04, 0.95) skewX(3deg); opacity: 0.92; }}
        100% {{ transform: scale(0.93, 1.08) skewX(-3deg); opacity: 1; }}
      }}

      @keyframes flameInner {{
        0% {{ transform: scale(0.9, 0.92); opacity: 0.85; }}
        100% {{ transform: scale(1.08, 1.12); opacity: 1; }}
      }}

      @keyframes emberRise {{
        0% {{ transform: translate(0, 0) scale(1); opacity: 0; }}
        20% {{ opacity: 0.95; }}
        70% {{ transform: translate(5px, -22px) scale(0.75); opacity: 0.65; }}
        100% {{ transform: translate(-4px, -38px) scale(0.3); opacity: 0; }}
      }}

      @keyframes tuxBreathe {{
        0% {{ transform: translateY(0) scaleY(1); }}
        100% {{ transform: translateY(-0.8px) scaleY(1.02); }}
      }}

      @keyframes steamRise {{
        0% {{ transform: translate(0, 0) scale(0.85); opacity: 0; }}
        25% {{ opacity: 0.62; }}
        70% {{ transform: translate(3px, -11px) scale(1.05); opacity: 0.35; }}
        100% {{ transform: translate(-2px, -20px) scale(1.15); opacity: 0; }}
      }}

      @keyframes snowA {{
        0% {{ transform: translate(0, 0); opacity: 0; }}
        10% {{ opacity: 0.85; }}
        50% {{ transform: translate(11px, 140px); opacity: 0.9; }}
        90% {{ opacity: 0.7; }}
        100% {{ transform: translate(-5px, 280px); opacity: 0; }}
      }}

      @keyframes snowB {{
        0% {{ transform: translate(0, 0); opacity: 0; }}
        12% {{ opacity: 0.7; }}
        50% {{ transform: translate(-12px, 140px); opacity: 0.78; }}
        90% {{ opacity: 0.55; }}
        100% {{ transform: translate(7px, 280px); opacity: 0; }}
      }}

      @keyframes snowC {{
        0% {{ transform: translate(0, 0); opacity: 0; }}
        12% {{ opacity: 0.55; }}
        50% {{ transform: translate(8px, 140px); opacity: 0.65; }}
        90% {{ opacity: 0.45; }}
        100% {{ transform: translate(-8px, 280px); opacity: 0; }}
      }}

      @media (prefers-reduced-motion: reduce) {{
        *, *::before, *::after {{
          animation-play-state: paused !important;
        }}
      }}
    ]]></style>
  </defs>

  <g clip-path="url(#card-clip)">
    <!-- 1. Arctic Night Sky -->
    <g id="sky">
      <rect width="900" height="260" fill="url(#sky-grad)"/>
    </g>

    <!-- 2. Stars -->
    <g id="stars" fill="{sky['stars']}">
{stars_markup}
    </g>

    <!-- 3. Aurora Borealis -->
    <g id="aurora">
      <g class="aurora-1" filter="url(#aurora-blur-soft)">
        <path d="M-40 128 C75 62, 165 138, 285 88 C395 42, 480 118, 615 62 C685 34, 745 58, 795 44 L795 16 C735 30, 670 10, 600 38 C468 90, 385 16, 270 62 C152 110, 65 36, -40 100 Z" fill="url(#aurora-g1)"/>
      </g>
      <g class="aurora-1" filter="url(#aurora-blur)">
        <path d="M-20 122 C88 68, 178 134, 294 84 C402 38, 488 112, 622 58 C680 34, 730 52, 770 42 L770 28 C725 38, 672 22, 612 46 C482 96, 398 24, 286 70 C172 118, 84 52, -20 106 Z" fill="url(#aurora-g1)" opacity="0.85"/>
      </g>
      <g class="aurora-2" filter="url(#aurora-blur)">
        <path d="M35 84 C140 132, 235 46, 355 96 C465 142, 560 56, 690 92 C740 106, 785 88, 830 74 L830 48 C780 62, 735 78, 682 64 C554 28, 460 112, 348 68 C228 20, 134 104, 35 58 Z" fill="url(#aurora-g2)" opacity="0.82"/>
      </g>
    </g>

    <!-- 4. Distant Mountains -->
    <g id="mountains">
      <path d="M0 202 L48 158 L94 182 L156 134 L218 176 L278 144 L344 186 L402 152 L462 184 L528 138 L592 178 L646 154 L710 186 L776 148 L842 180 L900 156 L900 220 L0 220 Z" fill="{mtn['far']}"/>
      <path d="M156 134 L172 162 L152 156 L142 170 L124 166 Z" fill="{mtn['ridgeHighlight']}" opacity="0.55"/>
      <path d="M278 144 L294 168 L276 164 L264 176 L248 168 Z" fill="{mtn['ridgeHighlight']}" opacity="0.45"/>
      <path d="M528 138 L546 166 L526 158 L512 172 L496 164 Z" fill="{mtn['ridgeHighlight']}" opacity="0.55"/>
      <path d="M776 148 L792 172 L774 166 L762 178 L748 170 Z" fill="{mtn['ridgeHighlight']}" opacity="0.42"/>
      <path d="M0 208 L76 174 L142 196 L232 166 L312 198 L398 172 L482 200 L566 176 L654 198 L748 174 L828 196 L900 180 L900 230 L0 230 Z" fill="{mtn['mid']}"/>
    </g>

    <!-- 5. Snowy Plain -->
    <g id="snow-plain">
      <path d="M0 198 C160 184, 300 212, 480 196 C640 182, 780 190, 900 198 L900 260 L0 260 Z" fill="url(#snow-grad-back)"/>
      <path d="M0 224 C150 206, 330 234, 520 214 C670 198, 795 212, 900 220 L900 260 L0 260 Z" fill="url(#snow-grad-front)"/>
      <ellipse class="fire-pool" cx="684" cy="228" rx="68" ry="18" fill="url(#fire-light-grad)"/>
    </g>

    <!-- 6. Campsite (Tent & Campfire) -->
    <g id="campsite">
      <g id="tent">
        <ellipse cx="798" cy="218" rx="54" ry="8" fill="{snow['shadow']}" opacity="0.45"/>
        <polygon points="784,154 832,162 854,216 806,216" fill="{tent['sideWall']}"/>
        <polygon points="738,214 784,154 806,216" fill="{tent['frontWall']}"/>
        <polygon class="tent-glow" points="755,214 780,174 794,215" fill="url(#tent-glow-grad)"/>
        <polygon points="752,214 780,174 762,214" fill="{tent['flap']}"/>
        <polygon points="794,215 780,174 801,215" fill="{tent['sideWall']}"/>
        <path d="M782 154 L833 162 L830 166 L782 158 Z" fill="{snow['frontTop']}"/>
        <line x1="738" y1="214" x2="725" y2="219" stroke="#3c557d" stroke-width="1.2"/>
        <circle cx="725" cy="219" r="1.4" fill="#2a3d5e"/>
      </g>

      <g id="campfire" transform="translate(682, 222)">
        <ellipse cx="-14" cy="3" rx="4.2" ry="2.6" fill="#3b4963"/>
        <ellipse cx="-7" cy="5" rx="4.5" ry="2.8" fill="#4b5b78"/>
        <ellipse cx="2" cy="5.5" rx="4.6" ry="2.7" fill="#354259"/>
        <ellipse cx="10" cy="4.5" rx="4.4" ry="2.6" fill="#4d5e7c"/>
        <ellipse cx="16" cy="2" rx="3.8" ry="2.4" fill="#3b4963"/>

        <rect x="-15" y="-2" width="28" height="5" rx="2.2" transform="rotate(14)" fill="#5c3a21"/>
        <rect x="-13" y="-1" width="28" height="5" rx="2.2" transform="rotate(-16)" fill="#472b17"/>

        <path class="flame-outer" d="M-10 0 C-12 -10, -4 -17, 0 -27 C5 -17, 13 -10, 10 0 C7 4, -7 4, -10 0 Z" fill="{fire['outer']}"/>
        <path class="flame-mid" d="M-6.5 0 C-8 -8, -2 -14, 0 -21 C4 -13, 8 -8, 6.5 0 C4 3, -4 3, -6.5 0 Z" fill="{fire['mid']}"/>
        <path class="flame-inner" d="M-3.5 0 C-4.5 -5, -1 -9, 0 -14 C2 -9, 4.5 -5, 3.5 0 C2 2, -2 2, -3.5 0 Z" fill="{fire['inner']}"/>

        <circle class="ember-1" cx="-3" cy="-18" r="1.3" fill="{fire['inner']}"/>
        <circle class="ember-2" cx="4" cy="-21" r="1.1" fill="{fire['mid']}"/>
        <circle class="ember-3" cx="0" cy="-24" r="1.4" fill="{fire['inner']}"/>
        <circle class="ember-4" cx="-5" cy="-15" r="1.0" fill="{fire['outer']}"/>
      </g>
    </g>

    <!-- 7. Tux the Linux Penguin -->
    <g id="tux" transform="translate(578, 174)">
      <ellipse cx="32" cy="54" rx="30" ry="5" fill="{snow['shadow']}" opacity="0.5"/>

      <g id="tux-log">
        <rect x="4" y="42" width="56" height="12" rx="5.5" fill="#52331d"/>
        <ellipse cx="6" cy="48" rx="3.2" ry="5.5" fill="#7d5333"/>
        <path d="M10 42 C18 40, 28 41, 34 43 C27 45, 16 44, 10 42 Z" fill="{snow['frontBottom']}"/>
      </g>

      <g class="tux-breathe">
        <ellipse cx="19" cy="34" rx="5" ry="11" transform="rotate(18 19 34)" fill="{tux['body']}"/>
        <ellipse cx="32" cy="31" rx="14.5" ry="17" fill="{tux['body']}"/>
        <ellipse cx="34" cy="33" rx="10" ry="13.5" fill="{tux['belly']}"/>
        <circle cx="32" cy="14" r="10.8" fill="{tux['body']}"/>

        <ellipse cx="30" cy="13.2" rx="2.6" ry="3.1" fill="#ffffff"/>
        <ellipse cx="36.2" cy="13.2" rx="2.5" ry="3.1" fill="#ffffff"/>
        <circle cx="30.8" cy="13.5" r="1.35" fill="#0b0e17"/>
        <circle cx="36.8" cy="13.5" r="1.35" fill="#0b0e17"/>
        <circle cx="31.3" cy="12.7" r="0.5" fill="#ffffff"/>
        <circle cx="37.3" cy="12.7" r="0.5" fill="#ffffff"/>

        <path d="M29.5 16.8 C32.5 15.5, 36.5 15.6, 39.2 17.5 C36.5 19.6, 32 19.8, 29.5 16.8 Z" fill="{tux['beak']}"/>
        <path d="M30.5 17.3 C33.2 18.2, 36 18.1, 38.2 17.4" fill="none" stroke="#c96f00" stroke-width="0.6"/>

        <g id="tux-beanie">
          <circle cx="29.5" cy="0.5" r="3.4" fill="{tux['belly']}"/>
          <path d="M21 10.5 C21 3, 27 0.5, 32 0.5 C37 0.5, 42.5 3.2, 42.5 10.5 Z" fill="{tux['beanie']}"/>
          <rect x="20.2" y="8.2" width="23.2" height="4.2" rx="2" fill="{tux['beanieBrim']}"/>
          <path d="M24 8.5 V12 M28 8.5 V12 M32 8.5 V12 M36 8.5 V12 M40 8.5 V12" stroke="{tux['beanieTrim']}" stroke-width="0.9"/>
        </g>

        <ellipse cx="44" cy="31" rx="4.5" ry="9.5" transform="rotate(-38 44 31)" fill="{tux['body']}"/>

        <g id="mug" transform="translate(47, 26)">
          <path d="M7.5 2 C10.5 2, 10.5 7.5, 7.5 7.5" fill="none" stroke="{tux['mug']}" stroke-width="1.6"/>
          <rect x="0" y="0.5" width="8" height="8.5" rx="1.6" fill="{tux['mug']}"/>
          <ellipse cx="4" cy="0.8" rx="3.8" ry="1.1" fill="#fff5e6"/>
          <path class="steam-1" d="M2.2 -1 C1 -4, 3.6 -6.5, 2.2 -10" fill="none" stroke="{snow['frontBottom']}" stroke-width="1.1" stroke-linecap="round"/>
          <path class="steam-2" d="M4.6 -1.5 C5.8 -4.5, 3.4 -7, 4.8 -10.5" fill="none" stroke="{snow['frontBottom']}" stroke-width="1.1" stroke-linecap="round"/>
          <path class="steam-3" d="M6.4 -1 C5.4 -3.8, 7.2 -6, 6.2 -9" fill="none" stroke="{snow['frontBottom']}" stroke-width="0.9" stroke-linecap="round"/>
        </g>
      </g>

      <path d="M22 47 C24 44.5, 29 45, 31 48 C28.5 49.5, 23.5 49.5, 22 47 Z" fill="{tux['beak']}"/>
      <path d="M35 47.5 C37 45, 42 45, 44.5 47.8 C42 49.6, 37 49.6, 35 47.5 Z" fill="{tux['beak']}"/>
    </g>

    <!-- 8. Falling Snow -->
    <g id="snowfall" fill="{snow['flakes']}">
{snow_markup}
    </g>
  </g>
</svg>
"""


def verify_svg(svg_path: Path, max_bytes: int = DEFAULT_MAX_BYTES) -> dict:
    """Run XML, CSP security, accessibility, layer, and byte-budget checks on an SVG."""
    errors: list[str] = []

    if not svg_path.exists():
        return {
            "ok": False,
            "path": str(svg_path),
            "bytes": 0,
            "max_bytes": max_bytes,
            "errors": [f"File not found: {svg_path}"],
        }

    raw_bytes = svg_path.read_bytes()
    size = len(raw_bytes)
    text = raw_bytes.decode("utf-8", errors="replace")

    if size > max_bytes:
        errors.append(f"Size {size} bytes exceeds budget of {max_bytes} bytes")

    try:
        root = ET.fromstring(text)
    except ET.ParseError as exc:
        errors.append(f"Invalid XML: {exc}")
        return {
            "ok": False,
            "path": str(svg_path),
            "bytes": size,
            "max_bytes": max_bytes,
            "errors": errors,
        }

    if not root.tag.endswith("svg"):
        errors.append(f"Root element must be <svg>, got {root.tag}")

    for attr in ("viewBox", "role", "aria-label"):
        if not root.attrib.get(attr, "").strip():
            errors.append(f"Missing required <svg> attribute: {attr}")

    found_ids = {elem.attrib["id"] for elem in root.iter() if "id" in elem.attrib}
    missing_layers = [layer for layer in REQUIRED_LAYERS if layer not in found_ids]
    if missing_layers:
        errors.append(f"Missing required layer IDs: {', '.join(missing_layers)}")

    # GitHub CSP & security checks (skipping the SVG xmlns URL itself)
    text_without_xmlns = text.replace("http://www.w3.org/2000/svg", "")
    csp_patterns = (
        (r"<\s*script\b", "Disallowed <script> element"),
        (r"<\s*foreignObject\b", "Disallowed <foreignObject> element"),
        (r"\bon[a-z]+\s*=", "Disallowed inline event handler (on*=)"),
        (r"javascript:", "Disallowed javascript: URI"),
        (r"https?://", "Disallowed external http(s):// reference"),
    )
    for pattern, message in csp_patterns:
        if re.search(pattern, text_without_xmlns, flags=re.IGNORECASE):
            errors.append(message)

    if "prefers-reduced-motion" not in text:
        errors.append("Missing @media (prefers-reduced-motion: reduce) rule")

    return {
        "ok": len(errors) == 0,
        "path": str(svg_path),
        "bytes": size,
        "max_bytes": max_bytes,
        "layers_found": [layer for layer in REQUIRED_LAYERS if layer in found_ids],
        "errors": errors,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Build and verify self-contained animated SVG profile banners."
    )
    sub = parser.add_subparsers(dest="command", required=True)

    build_p = sub.add_parser("build", help="Render an SVG banner from a theme JSON.")
    build_p.add_argument("--theme", type=Path, required=True, help="Path to theme JSON.")
    build_p.add_argument("--out", type=Path, required=True, help="Output SVG path.")
    build_p.add_argument(
        "--max-bytes",
        type=int,
        default=DEFAULT_MAX_BYTES,
        help=f"Max allowed SVG size in bytes (default: {DEFAULT_MAX_BYTES}).",
    )
    build_p.add_argument("--json", action="store_true", help="Print JSON output.")

    verify_p = sub.add_parser("verify", help="Verify an SVG against pipeline gates.")
    verify_p.add_argument("--svg", type=Path, required=True, help="SVG file to verify.")
    verify_p.add_argument(
        "--max-bytes",
        type=int,
        default=DEFAULT_MAX_BYTES,
        help=f"Max allowed SVG size in bytes (default: {DEFAULT_MAX_BYTES}).",
    )
    verify_p.add_argument("--json", action="store_true", help="Print JSON output.")

    args = parser.parse_args(argv)

    if args.command == "build":
        theme = json.loads(args.theme.read_text(encoding="utf-8"))
        svg_markup = render_svg(theme)
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(svg_markup, encoding="utf-8")
        result = verify_svg(args.out, max_bytes=args.max_bytes)
        result["theme"] = theme.get("name")
    else:
        result = verify_svg(args.svg, max_bytes=args.max_bytes)

    if args.json:
        print(json.dumps(result, indent=2))
    else:
        status = "PASS" if result["ok"] else "FAIL"
        print(
            f"[{status}] {result['path']} ({result['bytes']} / {result['max_bytes']} bytes)"
        )
        for err in result["errors"]:
            print(f"  - {err}", file=sys.stderr)

    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
