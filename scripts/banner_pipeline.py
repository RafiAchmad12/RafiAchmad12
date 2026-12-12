#!/usr/bin/env python3
"""Self-contained animated SVG banner generator and quality-gate verifier.

Supports multiple scene templates (`arctic-aurora`, `alpine-blue-hour`) driven
by JSON theme tokens. Designed for CI pipelines, local builds, and AI/MCP tool
harnesses to produce GitHub-CSP-safe, accessible, <=30 KB animated SVG banners.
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

SCENE_LAYERS: dict[str, tuple[str, ...]] = {
    "arctic-aurora": (
        "sky",
        "stars",
        "aurora",
        "mountains",
        "snow-plain",
        "campsite",
        "tux",
        "snowfall",
    ),
    "alpine-blue-hour": (
        "sky",
        "stars",
        "mountains",
        "mist",
        "forest",
        "clearing",
        "campsite",
        "tux",
        "particles",
    ),
}

DEFAULT_SCENE = "arctic-aurora"
DEFAULT_MAX_BYTES = 30720
HEX_RE = re.compile(r"^#[0-9a-fA-F]{6}$")


def _validate_theme(theme: dict, required_sections: tuple[str, ...]) -> None:
    """Validate required fields, scene name, and hex colors in a theme config."""
    for key in ("name", "ariaLabel", "canvas", "palette", "particles"):
        if key not in theme:
            raise ValueError(f"Missing required top-level key: '{key}'")

    palette = theme["palette"]
    for section in required_sections:
        if section not in palette:
            raise ValueError(f"Missing palette section: '{section}'")
        for token, value in palette[section].items():
            if not isinstance(value, str) or not HEX_RE.match(value):
                raise ValueError(
                    f"Invalid hex color at palette.{section}.{token}: {value!r}"
                )


def _generate_arctic_stars(seed: int, count: int) -> str:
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


def _generate_twilight_stars(seed: int, count: int) -> str:
    """Generate faint early blue-hour stars across the upper twilight sky."""
    rng = random.Random(seed)
    classes = ("s1", "s2", "s3")
    lines: list[str] = []

    for idx in range(count):
        cx = rng.randint(28, 874)
        cy = rng.randint(12, 82)
        r = round(rng.uniform(0.7, 1.3), 1)
        op = round(rng.uniform(0.32, 0.72), 2)
        cls = classes[idx % len(classes)]
        lines.append(
            f'      <circle class="star {cls}" cx="{cx}" cy="{cy}" r="{r}" opacity="{op}"/>'
        )
    return "\n".join(lines)


def _generate_fireflies(seed: int, count: int, core: str, glow: str) -> str:
    """Generate softly glowing fireflies drifting across the clearing and trees."""
    rng = random.Random(seed + 2)
    classes = ("ff-a", "ff-b", "ff-c")
    lines: list[str] = []

    for idx in range(count):
        cx = rng.randint(36, 868)
        cy = rng.randint(145, 242)
        r = round(rng.uniform(1.1, 1.8), 1)
        delay = round(-rng.uniform(0.2, 6.8), 1)
        cls = classes[idx % len(classes)]
        lines.append(
            f'      <g class="firefly {cls}" style="animation-delay: {delay}s">'
            f'<circle cx="{cx}" cy="{cy}" r="{round(r * 2.6, 1)}" fill="{glow}" opacity="0.26"/>'
            f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{core}"/></g>'
        )
    return "\n".join(lines)


def _pine_tree(cx: float, base_y: float, height: float, width: float, fill: str, sway_cls: str = "") -> str:
    """Build a crisp 3-tier alpine pine/spruce silhouette."""
    half = width / 2.0
    top_y = base_y - height
    t1_y = top_y + height * 0.34
    t2_y = top_y + height * 0.66
    cls_attr = f' class="{sway_cls}"' if sway_cls else ""
    d = (
        f"M{cx:.1f} {top_y:.1f} "
        f"L{cx + half * 0.56:.1f} {t1_y:.1f} L{cx + half * 0.30:.1f} {t1_y - 2:.1f} "
        f"L{cx + half * 0.80:.1f} {t2_y:.1f} L{cx + half * 0.45:.1f} {t2_y - 2:.1f} "
        f"L{cx + half:.1f} {base_y:.1f} L{cx - half:.1f} {base_y:.1f} "
        f"L{cx - half * 0.45:.1f} {t2_y - 2:.1f} L{cx - half * 0.80:.1f} {t2_y:.1f} "
        f"L{cx - half * 0.30:.1f} {t1_y - 2:.1f} L{cx - half * 0.56:.1f} {t1_y:.1f} Z"
    )
    return f'        <path{cls_attr} d="{d}" fill="{fill}"/>'


def _render_arctic_aurora(theme: dict) -> str:
    """Render the arctic aurora night sky scene with snow and Tux."""
    _validate_theme(
        theme, ("sky", "aurora", "mountains", "snow", "tent", "fire", "tux")
    )

    canvas = theme["canvas"]
    width = int(canvas["width"])
    height = int(canvas["height"])
    rx = int(canvas["rx"])
    aria_label = html.escape(str(theme["ariaLabel"]), quote=True)

    p = theme["palette"]
    sky, aurora, mtn, snow, tent, fire, tux = (
        p["sky"],
        p["aurora"],
        p["mountains"],
        p["snow"],
        p["tent"],
        p["fire"],
        p["tux"],
    )

    particles = theme["particles"]
    seed = int(particles["seed"])
    stars_markup = _generate_arctic_stars(seed, int(particles["starCount"]))
    snow_markup = _generate_snowflakes(seed, int(particles.get("snowCount", 26)))

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 900 260" width="{width}" height="{height}" data-scene="arctic-aurora" role="img" aria-label="{aria_label}">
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
      .star {{ transform-box: fill-box; transform-origin: center; }}
      .s1 {{ animation: twinkle 2.4s ease-in-out infinite alternate; }}
      .s2 {{ animation: twinkle 3.1s ease-in-out 0.7s infinite alternate; }}
      .s3 {{ animation: twinkle 3.8s ease-in-out 1.4s infinite alternate; }}
      .s4 {{ animation: twinkle 2.7s ease-in-out 2.1s infinite alternate; }}
      .aurora-1 {{ transform-box: fill-box; transform-origin: center; animation: auroraWaveA 9s ease-in-out infinite alternate; }}
      .aurora-2 {{ transform-box: fill-box; transform-origin: center; animation: auroraWaveB 11.5s ease-in-out infinite alternate; }}
      .tent-glow {{ animation: tentPulse 2.4s ease-in-out infinite alternate; }}
      .fire-pool {{ transform-box: fill-box; transform-origin: center; animation: firePool 1.5s ease-in-out infinite alternate; }}
      .flame-outer {{ transform-box: fill-box; transform-origin: center bottom; animation: flameOuter 1.35s ease-in-out infinite alternate; }}
      .flame-mid {{ transform-box: fill-box; transform-origin: center bottom; animation: flameMid 1.2s ease-in-out 0.2s infinite alternate; }}
      .flame-inner {{ transform-box: fill-box; transform-origin: center bottom; animation: flameInner 1.6s ease-in-out 0.4s infinite alternate; }}
      .ember-1 {{ animation: emberRise 2.4s ease-out infinite; }}
      .ember-2 {{ animation: emberRise 2.9s ease-out 0.9s infinite; }}
      .ember-3 {{ animation: emberRise 2.1s ease-out 1.5s infinite; }}
      .ember-4 {{ animation: emberRise 3.2s ease-out 0.4s infinite; }}
      .tux-breathe {{ transform-box: fill-box; transform-origin: center bottom; animation: tuxBreathe 3.6s ease-in-out infinite alternate; }}
      .steam-1 {{ animation: steamRise 2.8s ease-in-out infinite; }}
      .steam-2 {{ animation: steamRise 3.2s ease-in-out 0.9s infinite; }}
      .steam-3 {{ animation: steamRise 2.6s ease-in-out 1.7s infinite; }}
      .flake-a {{ animation: snowA 6.5s linear infinite; }}
      .flake-b {{ animation: snowB 8.2s linear infinite; }}
      .flake-c {{ animation: snowC 9.6s linear infinite; }}

      @keyframes twinkle {{ 0% {{ opacity: 0.25; transform: scale(0.75); }} 100% {{ opacity: 1; transform: scale(1.18); }} }}
      @keyframes auroraWaveA {{ 0% {{ transform: translate(-18px, 3px) scaleY(0.94) skewX(-3deg); opacity: 0.65; }} 50% {{ transform: translate(10px, -4px) scaleY(1.06) skewX(2deg); opacity: 0.92; }} 100% {{ transform: translate(26px, 2px) scaleY(0.98) skewX(5deg); opacity: 0.72; }} }}
      @keyframes auroraWaveB {{ 0% {{ transform: translate(20px, -2px) scaleY(1.04) skewX(4deg); opacity: 0.55; }} 50% {{ transform: translate(-8px, 5px) scaleY(0.92) skewX(-2deg); opacity: 0.85; }} 100% {{ transform: translate(-24px, -3px) scaleY(1.08) skewX(-5deg); opacity: 0.62; }} }}
      @keyframes tentPulse {{ 0% {{ opacity: 0.82; }} 100% {{ opacity: 1; }} }}
      @keyframes firePool {{ 0% {{ transform: scale(0.94); opacity: 0.72; }} 100% {{ transform: scale(1.07); opacity: 1; }} }}
      @keyframes flameOuter {{ 0% {{ transform: scale(0.94, 0.92) skewX(-3deg); opacity: 0.9; }} 50% {{ transform: scale(1.03, 1.07) skewX(2deg); opacity: 1; }} 100% {{ transform: scale(0.97, 1.02) skewX(4deg); opacity: 0.88; }} }}
      @keyframes flameMid {{ 0% {{ transform: scale(1.04, 0.95) skewX(3deg); opacity: 0.92; }} 100% {{ transform: scale(0.93, 1.08) skewX(-3deg); opacity: 1; }} }}
      @keyframes flameInner {{ 0% {{ transform: scale(0.9, 0.92); opacity: 0.85; }} 100% {{ transform: scale(1.08, 1.12); opacity: 1; }} }}
      @keyframes emberRise {{ 0% {{ transform: translate(0, 0) scale(1); opacity: 0; }} 20% {{ opacity: 0.95; }} 70% {{ transform: translate(5px, -22px) scale(0.75); opacity: 0.65; }} 100% {{ transform: translate(-4px, -38px) scale(0.3); opacity: 0; }} }}
      @keyframes tuxBreathe {{ 0% {{ transform: translateY(0) scaleY(1); }} 100% {{ transform: translateY(-0.8px) scaleY(1.02); }} }}
      @keyframes steamRise {{ 0% {{ transform: translate(0, 0) scale(0.85); opacity: 0; }} 25% {{ opacity: 0.62; }} 70% {{ transform: translate(3px, -11px) scale(1.05); opacity: 0.35; }} 100% {{ transform: translate(-2px, -20px) scale(1.15); opacity: 0; }} }}
      @keyframes snowA {{ 0% {{ transform: translate(0, 0); opacity: 0; }} 10% {{ opacity: 0.85; }} 50% {{ transform: translate(11px, 140px); opacity: 0.9; }} 90% {{ opacity: 0.7; }} 100% {{ transform: translate(-5px, 280px); opacity: 0; }} }}
      @keyframes snowB {{ 0% {{ transform: translate(0, 0); opacity: 0; }} 12% {{ opacity: 0.7; }} 50% {{ transform: translate(-12px, 140px); opacity: 0.78; }} 90% {{ opacity: 0.55; }} 100% {{ transform: translate(7px, 280px); opacity: 0; }} }}
      @keyframes snowC {{ 0% {{ transform: translate(0, 0); opacity: 0; }} 12% {{ opacity: 0.55; }} 50% {{ transform: translate(8px, 140px); opacity: 0.65; }} 90% {{ opacity: 0.45; }} 100% {{ transform: translate(-8px, 280px); opacity: 0; }} }}

      @media (prefers-reduced-motion: reduce) {{
        *, *::before, *::after {{ animation-play-state: paused !important; }}
      }}
    ]]></style>
  </defs>

  <g clip-path="url(#card-clip)">
    <g id="sky">
      <rect width="900" height="260" fill="url(#sky-grad)"/>
    </g>

    <g id="stars" fill="{sky['stars']}">
{stars_markup}
    </g>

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

    <g id="mountains">
      <path d="M0 202 L48 158 L94 182 L156 134 L218 176 L278 144 L344 186 L402 152 L462 184 L528 138 L592 178 L646 154 L710 186 L776 148 L842 180 L900 156 L900 220 L0 220 Z" fill="{mtn['far']}"/>
      <path d="M156 134 L172 162 L152 156 L142 170 L124 166 Z" fill="{mtn['ridgeHighlight']}" opacity="0.55"/>
      <path d="M278 144 L294 168 L276 164 L264 176 L248 168 Z" fill="{mtn['ridgeHighlight']}" opacity="0.45"/>
      <path d="M528 138 L546 166 L526 158 L512 172 L496 164 Z" fill="{mtn['ridgeHighlight']}" opacity="0.55"/>
      <path d="M776 148 L792 172 L774 166 L762 178 L748 170 Z" fill="{mtn['ridgeHighlight']}" opacity="0.42"/>
      <path d="M0 208 L76 174 L142 196 L232 166 L312 198 L398 172 L482 200 L566 176 L654 198 L748 174 L828 196 L900 180 L900 230 L0 230 Z" fill="{mtn['mid']}"/>
    </g>

    <g id="snow-plain">
      <path d="M0 198 C160 184, 300 212, 480 196 C640 182, 780 190, 900 198 L900 260 L0 260 Z" fill="url(#snow-grad-back)"/>
      <path d="M0 224 C150 206, 330 234, 520 214 C670 198, 795 212, 900 220 L900 260 L0 260 Z" fill="url(#snow-grad-front)"/>
      <ellipse class="fire-pool" cx="684" cy="228" rx="68" ry="18" fill="url(#fire-light-grad)"/>
    </g>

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

    <g id="snowfall" fill="{snow['flakes']}">
{snow_markup}
    </g>
  </g>
</svg>
"""


def _render_alpine_blue_hour(theme: dict) -> str:
    """Render the Alpine blue-hour forest campsite scene with Tux and hot chocolate."""
    _validate_theme(
        theme,
        ("sky", "mountains", "forest", "clearing", "tent", "fire", "tux", "particles"),
    )

    canvas = theme["canvas"]
    width = int(canvas["width"])
    height = int(canvas["height"])
    rx = int(canvas["rx"])
    aria_label = html.escape(str(theme["ariaLabel"]), quote=True)

    p = theme["palette"]
    sky, mtn, forest, clr, tent, fire, tux, part = (
        p["sky"],
        p["mountains"],
        p["forest"],
        p["clearing"],
        p["tent"],
        p["fire"],
        p["tux"],
        p["particles"],
    )

    particles = theme["particles"]
    seed = int(particles["seed"])
    stars_markup = _generate_twilight_stars(seed, int(particles["starCount"]))
    fireflies_markup = _generate_fireflies(
        seed,
        int(particles.get("fireflyCount", 18)),
        part["fireflyCore"],
        part["fireflyGlow"],
    )

    # Layered pine treeline: background (#1c4a3e), mid (#143830), left/tent pines (#0d2622)
    back_pines = "\n".join([
        _pine_tree(22, 186, 62, 32, forest["light"], "pine-sway-1"),
        _pine_tree(54, 184, 74, 38, forest["light"], "pine-sway-2"),
        _pine_tree(90, 185, 58, 30, forest["light"], "pine-sway-3"),
        _pine_tree(128, 183, 82, 42, forest["light"], "pine-sway-1"),
        _pine_tree(168, 186, 66, 34, forest["light"], "pine-sway-2"),
        _pine_tree(212, 184, 78, 40, forest["light"], "pine-sway-3"),
        _pine_tree(254, 186, 60, 32, forest["light"], "pine-sway-1"),
        _pine_tree(298, 184, 72, 36, forest["light"], "pine-sway-2"),
        _pine_tree(344, 186, 56, 30, forest["light"], "pine-sway-3"),
        _pine_tree(388, 185, 64, 34, forest["light"], "pine-sway-1"),
        _pine_tree(436, 186, 50, 26, forest["light"], "pine-sway-2"),
        _pine_tree(724, 184, 62, 34, forest["light"], "pine-sway-3"),
        _pine_tree(764, 183, 86, 44, forest["light"], "pine-sway-1"),
        _pine_tree(812, 185, 96, 48, forest["light"], "pine-sway-2"),
        _pine_tree(858, 186, 78, 40, forest["light"], "pine-sway-3"),
    ])

    mid_pines = "\n".join([
        _pine_tree(12, 198, 88, 46, forest["mid"], "pine-sway-2"),
        _pine_tree(66, 196, 102, 50, forest["mid"], "pine-sway-1"),
        _pine_tree(112, 195, 76, 40, forest["mid"], "pine-sway-3"),
        _pine_tree(158, 198, 96, 48, forest["mid"], "pine-sway-2"),
        _pine_tree(202, 196, 70, 38, forest["mid"], "pine-sway-1"),
        _pine_tree(248, 197, 86, 44, forest["mid"], "pine-sway-3"),
        _pine_tree(312, 196, 64, 34, forest["mid"], "pine-sway-2"),
        _pine_tree(366, 198, 54, 28, forest["mid"], "pine-sway-1"),
        _pine_tree(790, 200, 108, 54, forest["mid"], "pine-sway-2"),
        _pine_tree(844, 202, 92, 48, forest["mid"], "pine-sway-1"),
        _pine_tree(886, 200, 84, 44, forest["mid"], "pine-sway-3"),
    ])

    near_pines = "\n".join([
        _pine_tree(32, 214, 114, 58, forest["dark"], "pine-sway-1"),
        _pine_tree(84, 212, 92, 48, forest["dark"], "pine-sway-3"),
        _pine_tree(142, 214, 80, 42, forest["dark"], "pine-sway-2"),
        _pine_tree(190, 212, 62, 34, forest["dark"], "pine-sway-1"),
        _pine_tree(862, 216, 104, 54, forest["dark"], "pine-sway-2"),
    ])

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 900 260" width="{width}" height="{height}" data-scene="alpine-blue-hour" role="img" aria-label="{aria_label}">
  <defs>
    <clipPath id="card-clip">
      <rect width="900" height="260" rx="{rx}"/>
    </clipPath>

    <linearGradient id="sky-grad" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="{sky['top']}"/>
      <stop offset="62%" stop-color="{sky['mid']}"/>
      <stop offset="100%" stop-color="{sky['horizon']}"/>
    </linearGradient>

    <linearGradient id="mist-grad" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="{mtn['mist']}" stop-opacity="0"/>
      <stop offset="22%" stop-color="{mtn['mist']}" stop-opacity="0.28"/>
      <stop offset="55%" stop-color="{mtn['mist']}" stop-opacity="0.34"/>
      <stop offset="85%" stop-color="{mtn['mist']}" stop-opacity="0.22"/>
      <stop offset="100%" stop-color="{mtn['mist']}" stop-opacity="0"/>
    </linearGradient>

    <filter id="mist-blur" x="-10%" y="-40%" width="120%" height="180%">
      <feGaussianBlur stdDeviation="6"/>
    </filter>

    <linearGradient id="clearing-grad" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="{clr['top']}"/>
      <stop offset="100%" stop-color="{clr['bottom']}"/>
    </linearGradient>

    <radialGradient id="tent-glow-grad" cx="0.5" cy="0.72" r="0.65">
      <stop offset="0%" stop-color="{tent['glowCore']}"/>
      <stop offset="48%" stop-color="{tent['glowMid']}"/>
      <stop offset="100%" stop-color="{tent['glowEdge']}"/>
    </radialGradient>

    <radialGradient id="tent-spill-grad" cx="0.5" cy="0.5" r="0.5">
      <stop offset="0%" stop-color="{tent['glowMid']}" stop-opacity="0.32"/>
      <stop offset="100%" stop-color="{tent['glowEdge']}" stop-opacity="0"/>
    </radialGradient>

    <radialGradient id="fire-light-grad" cx="0.5" cy="0.5" r="0.5">
      <stop offset="0%" stop-color="{fire['poolCore']}" stop-opacity="0.44"/>
      <stop offset="55%" stop-color="{fire['poolEdge']}" stop-opacity="0.16"/>
      <stop offset="100%" stop-color="{fire['poolEdge']}" stop-opacity="0"/>
    </radialGradient>

    <style><![CDATA[
      .star {{ transform-box: fill-box; transform-origin: center; }}
      .s1 {{ animation: twinkle 3.2s ease-in-out infinite alternate; }}
      .s2 {{ animation: twinkle 4.1s ease-in-out 0.9s infinite alternate; }}
      .s3 {{ animation: twinkle 3.6s ease-in-out 1.8s infinite alternate; }}

      .mist-1 {{ animation: mistDriftA 13s ease-in-out infinite alternate; }}
      .mist-2 {{ animation: mistDriftB 16s ease-in-out infinite alternate; }}

      .pine-sway-1 {{ transform-box: fill-box; transform-origin: center bottom; animation: pineSwayA 6.4s ease-in-out infinite alternate; }}
      .pine-sway-2 {{ transform-box: fill-box; transform-origin: center bottom; animation: pineSwayB 7.8s ease-in-out 0.8s infinite alternate; }}
      .pine-sway-3 {{ transform-box: fill-box; transform-origin: center bottom; animation: pineSwayA 8.8s ease-in-out 1.6s infinite alternate; }}

      .tent-glow {{ animation: tentPulse 2.3s ease-in-out infinite alternate; }}
      .fire-pool {{ transform-box: fill-box; transform-origin: center; animation: firePool 1.5s ease-in-out infinite alternate; }}
      .flame-outer {{ transform-box: fill-box; transform-origin: center bottom; animation: flameOuter 1.35s ease-in-out infinite alternate; }}
      .flame-mid {{ transform-box: fill-box; transform-origin: center bottom; animation: flameMid 1.2s ease-in-out 0.25s infinite alternate; }}
      .flame-inner {{ transform-box: fill-box; transform-origin: center bottom; animation: flameInner 1.65s ease-in-out 0.4s infinite alternate; }}

      .tux-breathe {{ transform-box: fill-box; transform-origin: center bottom; animation: tuxBreathe 3.5s ease-in-out infinite alternate; }}
      .steam-1 {{ animation: steamCurlA 3.4s ease-in-out infinite; }}
      .steam-2 {{ animation: steamCurlB 4.1s ease-in-out 1.1s infinite; }}
      .steam-3 {{ animation: steamCurlA 3.8s ease-in-out 2.1s infinite; }}

      .ember-1 {{ animation: emberRise 2.5s ease-out infinite; }}
      .ember-2 {{ animation: emberRise 3.1s ease-out 0.8s infinite; }}
      .ember-3 {{ animation: emberRise 2.2s ease-out 1.5s infinite; }}
      .ember-4 {{ animation: emberRise 2.9s ease-out 0.4s infinite; }}
      .ember-5 {{ animation: emberRise 3.4s ease-out 1.9s infinite; }}

      .firefly {{ transform-box: fill-box; transform-origin: center; }}
      .ff-a {{ animation: fireflyA 5.6s ease-in-out infinite alternate; }}
      .ff-b {{ animation: fireflyB 6.8s ease-in-out infinite alternate; }}
      .ff-c {{ animation: fireflyC 7.9s ease-in-out infinite alternate; }}

      @keyframes twinkle {{
        0% {{ opacity: 0.28; transform: scale(0.8); }}
        100% {{ opacity: 0.95; transform: scale(1.12); }}
      }}
      @keyframes mistDriftA {{
        0% {{ transform: translateX(-22px); opacity: 0.72; }}
        100% {{ transform: translateX(24px); opacity: 0.96; }}
      }}
      @keyframes mistDriftB {{
        0% {{ transform: translateX(18px); opacity: 0.65; }}
        100% {{ transform: translateX(-24px); opacity: 0.9; }}
      }}
      @keyframes pineSwayA {{
        0% {{ transform: skewX(-0.9deg) rotate(-0.5deg); }}
        100% {{ transform: skewX(1.0deg) rotate(0.6deg); }}
      }}
      @keyframes pineSwayB {{
        0% {{ transform: skewX(0.8deg) rotate(0.4deg); }}
        100% {{ transform: skewX(-1.0deg) rotate(-0.6deg); }}
      }}
      @keyframes tentPulse {{
        0% {{ opacity: 0.84; }}
        100% {{ opacity: 1; }}
      }}
      @keyframes firePool {{
        0% {{ transform: scale(0.94); opacity: 0.74; }}
        100% {{ transform: scale(1.07); opacity: 1; }}
      }}
      @keyframes flameOuter {{
        0% {{ transform: scale(0.93, 0.92) skewX(-3deg); opacity: 0.9; }}
        50% {{ transform: scale(1.04, 1.07) skewX(2deg); opacity: 1; }}
        100% {{ transform: scale(0.96, 1.01) skewX(4deg); opacity: 0.88; }}
      }}
      @keyframes flameMid {{
        0% {{ transform: scale(1.04, 0.95) skewX(3deg); opacity: 0.92; }}
        100% {{ transform: scale(0.93, 1.08) skewX(-3deg); opacity: 1; }}
      }}
      @keyframes flameInner {{
        0% {{ transform: scale(0.9, 0.92); opacity: 0.86; }}
        100% {{ transform: scale(1.08, 1.12); opacity: 1; }}
      }}
      @keyframes tuxBreathe {{
        0% {{ transform: translateY(0) scaleY(1); }}
        100% {{ transform: translateY(-0.9px) scaleY(1.022); }}
      }}
      @keyframes steamCurlA {{
        0% {{ transform: translate(0, 0) scale(0.85); opacity: 0; }}
        25% {{ opacity: 0.68; }}
        65% {{ transform: translate(3.5px, -13px) scale(1.05); opacity: 0.38; }}
        100% {{ transform: translate(-2.5px, -23px) scale(1.18); opacity: 0; }}
      }}
      @keyframes steamCurlB {{
        0% {{ transform: translate(0, 0) scale(0.85); opacity: 0; }}
        25% {{ opacity: 0.6; }}
        65% {{ transform: translate(-3px, -12px) scale(1.06); opacity: 0.34; }}
        100% {{ transform: translate(3px, -22px) scale(1.15); opacity: 0; }}
      }}
      @keyframes emberRise {{
        0% {{ transform: translate(0, 0) scale(1); opacity: 0; }}
        20% {{ opacity: 0.95; }}
        70% {{ transform: translate(5px, -24px) scale(0.72); opacity: 0.62; }}
        100% {{ transform: translate(-4px, -42px) scale(0.25); opacity: 0; }}
      }}
      @keyframes fireflyA {{
        0% {{ transform: translate(0, 0) scale(0.78); opacity: 0.28; }}
        50% {{ transform: translate(7px, -6px) scale(1.15); opacity: 0.95; }}
        100% {{ transform: translate(-5px, 4px) scale(0.86); opacity: 0.42; }}
      }}
      @keyframes fireflyB {{
        0% {{ transform: translate(0, 0) scale(0.9); opacity: 0.88; }}
        50% {{ transform: translate(-8px, 5px) scale(0.7); opacity: 0.25; }}
        100% {{ transform: translate(6px, -7px) scale(1.12); opacity: 0.92; }}
      }}
      @keyframes fireflyC {{
        0% {{ transform: translate(0, 0) scale(0.75); opacity: 0.35; }}
        50% {{ transform: translate(5px, 6px) scale(1.1); opacity: 0.9; }}
        100% {{ transform: translate(-6px, -5px) scale(0.82); opacity: 0.45; }}
      }}

      @media (prefers-reduced-motion: reduce) {{
        *, *::before, *::after {{ animation-play-state: paused !important; }}
      }}
    ]]></style>
  </defs>

  <g clip-path="url(#card-clip)">
    <!-- 1. Alpine Blue-Hour Sky -->
    <g id="sky">
      <rect width="900" height="260" fill="url(#sky-grad)"/>
    </g>

    <!-- Faint Early Stars -->
    <g id="stars" fill="{sky['stars']}">
{stars_markup}
    </g>

    <!-- 2. Majestic Alps Mountain Range -->
    <g id="mountains">
      <!-- Distant misty Alpine ridges -->
      <path d="M0 162 L44 126 L88 144 L142 92 L198 134 L254 84 L318 128 L378 78 L444 124 L502 90 L562 132 L624 86 L688 128 L748 94 L810 132 L864 102 L900 120 L900 190 L0 190 Z" fill="{mtn['far']}"/>
      <path d="M254 84 L268 106 L250 102 L240 112 L228 106 Z" fill="{mtn['snowFacet']}" opacity="0.38"/>
      <path d="M378 78 L396 106 L376 98 L364 112 L348 104 Z" fill="{mtn['snowFacet']}" opacity="0.42"/>
      <path d="M624 86 L640 110 L622 104 L610 116 L596 108 Z" fill="{mtn['snowFacet']}" opacity="0.36"/>

      <!-- Sharper foreground Alpine peaks -->
      <path d="M0 184 L62 136 L112 158 L178 96 L246 152 L310 104 L368 146 L448 68 L528 148 L594 102 L658 146 L726 88 L792 142 L852 108 L900 136 L900 202 L0 202 Z" fill="{mtn['fore']}"/>

      <!-- Angular white & ice-blue snow facets -->
      <polygon points="178,96 208,136 184,126 172,140 164,122" fill="{mtn['snowFacet']}"/>
      <polygon points="178,96 164,122 148,128 158,112" fill="{mtn['snowShade']}"/>
      <polygon points="310,104 334,138 314,128 304,138 298,124" fill="{mtn['snowFacet']}"/>
      <polygon points="310,104 298,124 282,130 292,116" fill="{mtn['snowShade']}"/>
      <polygon points="448,68 486,120 458,108 446,124 434,102" fill="{mtn['snowFacet']}"/>
      <polygon points="448,68 434,102 410,116 424,94" fill="{mtn['snowShade']}"/>
      <polygon points="594,102 618,134 598,126 588,136 582,120" fill="{mtn['snowFacet']}"/>
      <polygon points="726,88 756,128 732,118 720,130 712,112" fill="{mtn['snowFacet']}"/>
      <polygon points="726,88 712,112 694,120 704,104" fill="{mtn['snowShade']}"/>
      <polygon points="852,108 874,134 854,126 842,132" fill="{mtn['snowFacet']}"/>
    </g>

    <!-- Drifting Foothill Mist -->
    <g id="mist" filter="url(#mist-blur)">
      <path class="mist-1" d="M-40 144 C110 134, 240 156, 400 142 C560 128, 710 152, 920 138 L920 164 C710 176, 560 154, 400 166 C240 178, 110 156, -40 166 Z" fill="url(#mist-grad)"/>
      <path class="mist-2" d="M20 156 C180 148, 340 166, 510 154 C670 142, 790 160, 930 150 L930 174 C790 182, 670 164, 510 176 C340 186, 180 170, 20 178 Z" fill="url(#mist-grad)" opacity="0.75"/>
    </g>

    <!-- 3. Layered Alpine Pine Forest -->
    <g id="forest">
      <g id="forest-back">
{back_pines}
      </g>
      <g id="forest-mid">
{mid_pines}
      </g>
      <g id="forest-near">
{near_pines}
      </g>
    </g>

    <!-- 4. Woodland Clearing & Mossy Floor -->
    <g id="clearing">
      <path d="M0 184 C140 174, 280 194, 460 182 C620 172, 760 180, 900 188 L900 260 L0 260 Z" fill="url(#clearing-grad)"/>
      <path d="M0 214 C180 202, 360 222, 540 208 C690 198, 800 208, 900 214 L900 260 L0 260 Z" fill="{clr['bottom']}"/>

      <!-- Smooth gray alpine boulders -->
      <g id="boulders">
        <path d="M238 224 C238 212, 256 206, 270 212 C280 216, 284 226, 276 230 L242 230 Z" fill="{clr['boulder']}"/>
        <path d="M244 218 C252 210, 266 210, 272 216 C264 218, 252 219, 244 218 Z" fill="{clr['boulderHighlight']}" opacity="0.55"/>
        <path d="M476 214 C478 204, 494 200, 506 206 C514 210, 514 218, 504 220 L480 220 Z" fill="{clr['boulder']}"/>
        <path d="M482 209 C490 203, 500 204, 505 208 C498 210, 488 210, 482 209 Z" fill="{clr['boulderHighlight']}" opacity="0.5"/>
        <path d="M506 216 C508 210, 518 208, 524 212 C528 215, 526 220, 518 221 L508 221 Z" fill="{clr['boulder']}"/>
      </g>

      <!-- Subtle woodland grass tufts -->
      <g id="grass-tufts" stroke="{clr['grass']}" stroke-width="1.6" stroke-linecap="round" fill="none">
        <path d="M286 228 L283 220 M288 228 L289 218 M291 228 L295 221"/>
        <path d="M412 222 L409 214 M414 222 L415 212 M417 222 L421 215"/>
        <path d="M538 226 L535 219 M540 226 L541 217 M543 226 L547 220"/>
        <path d="M726 226 L723 218 M728 226 L729 216 M731 226 L735 219"/>
      </g>

      <!-- Warm tent & campfire ground glow -->
      <ellipse class="tent-glow" cx="776" cy="218" rx="48" ry="12" fill="url(#tent-spill-grad)"/>
      <ellipse class="fire-pool" cx="684" cy="228" rx="72" ry="19" fill="url(#fire-light-grad)"/>
    </g>

    <!-- 5. Campsite (Tent & Campfire) -->
    <g id="campsite">
      <g id="tent">
        <ellipse cx="798" cy="218" rx="52" ry="7" fill="#091611" opacity="0.55"/>
        <polygon points="784,154 832,162 854,216 806,216" fill="{tent['sideWall']}"/>
        <polygon points="738,214 784,154 806,216" fill="{tent['frontWall']}"/>
        <polygon class="tent-glow" points="755,214 780,174 794,215" fill="url(#tent-glow-grad)"/>
        <polygon points="752,214 780,174 762,214" fill="{tent['flap']}"/>
        <polygon points="794,215 780,174 801,215" fill="{tent['sideWall']}"/>
        <line x1="738" y1="214" x2="725" y2="220" stroke="#4f6b8a" stroke-width="1.2"/>
        <circle cx="725" cy="220" r="1.4" fill="#3a4f66"/>
      </g>

      <g id="campfire" transform="translate(682, 222)">
        <ellipse cx="-15" cy="3" rx="4.4" ry="2.6" fill="{clr['boulder']}"/>
        <ellipse cx="-7" cy="5.5" rx="4.6" ry="2.8" fill="{clr['boulderHighlight']}"/>
        <ellipse cx="2" cy="5.8" rx="4.6" ry="2.7" fill="{clr['boulder']}"/>
        <ellipse cx="10" cy="4.8" rx="4.4" ry="2.6" fill="{clr['boulderHighlight']}"/>
        <ellipse cx="17" cy="2.2" rx="3.9" ry="2.4" fill="{clr['boulder']}"/>
        <rect x="-15" y="-2" width="28" height="5" rx="2.2" transform="rotate(14)" fill="#5c3a21"/>
        <rect x="-13" y="-1" width="28" height="5" rx="2.2" transform="rotate(-16)" fill="#472b17"/>
        <path class="flame-outer" d="M-10 0 C-12 -10, -4 -17, 0 -27 C5 -17, 13 -10, 10 0 C7 4, -7 4, -10 0 Z" fill="{fire['outer']}"/>
        <path class="flame-mid" d="M-6.5 0 C-8 -8, -2 -14, 0 -21 C4 -13, 8 -8, 6.5 0 C4 3, -4 3, -6.5 0 Z" fill="{fire['mid']}"/>
        <path class="flame-inner" d="M-3.5 0 C-4.5 -5, -1 -9, 0 -14 C2 -9, 4.5 -5, 3.5 0 C2 2, -2 2, -3.5 0 Z" fill="{fire['inner']}"/>
      </g>
    </g>

    <!-- Tux Seated on Wooden Log with Knit Scarf & Hot Chocolate -->
    <g id="tux" transform="translate(578, 174)">
      <ellipse cx="32" cy="54" rx="30" ry="5" fill="#091611" opacity="0.55"/>
      <g id="tux-log">
        <rect x="4" y="42" width="56" height="12" rx="5.5" fill="#52331d"/>
        <ellipse cx="6" cy="48" rx="3.2" ry="5.5" fill="#7d5333"/>
        <path d="M12 43 C24 41.5, 40 42, 52 43.5" fill="none" stroke="#6c4529" stroke-width="1"/>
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

        <!-- Cozy knit scarf -->
        <g id="tux-scarf">
          <path d="M23 23 C25 27, 24 34, 21 37 L27 38 C29 34, 30 27, 29 23 Z" fill="{tux['scarf']}"/>
          <line x1="23.2" y1="32" x2="27.8" y2="32.5" stroke="{tux['scarfStripe']}" stroke-width="1.6"/>
          <path d="M21.5 21.5 C27 24.5, 37 24.5, 42 21.2 C43 22.8, 42.5 25, 40.5 25.5 C35 27.5, 27 27.5, 22 25.2 C20.5 24.4, 20.5 22.5, 21.5 21.5 Z" fill="{tux['scarf']}"/>
          <path d="M25 23.6 C30 25.4, 35 25.4, 39.5 23.6" fill="none" stroke="{tux['scarfStripe']}" stroke-width="1.3" stroke-linecap="round"/>
        </g>

        <ellipse cx="44" cy="31" rx="4.5" ry="9.5" transform="rotate(-38 44 31)" fill="{tux['body']}"/>

        <!-- Hot chocolate mug & rising steam -->
        <g id="mug" transform="translate(47, 26)">
          <path d="M7.5 2 C10.5 2, 10.5 7.5, 7.5 7.5" fill="none" stroke="{tux['mug']}" stroke-width="1.6"/>
          <rect x="0" y="0.5" width="8" height="8.5" rx="1.6" fill="{tux['mug']}"/>
          <ellipse cx="4" cy="0.9" rx="3.8" ry="1.2" fill="#e6eef7"/>
          <ellipse cx="4" cy="1.1" rx="3.1" ry="0.9" fill="{tux['cocoa']}"/>
          <path class="steam-1" d="M2.2 -1 C0.8 -4.5, 3.8 -7.5, 2.0 -11.5" fill="none" stroke="{tux['steam']}" stroke-width="1.1" stroke-linecap="round"/>
          <path class="steam-2" d="M4.6 -1.4 C6.0 -4.8, 3.2 -8.2, 5.0 -12.0" fill="none" stroke="{tux['steam']}" stroke-width="1.1" stroke-linecap="round"/>
          <path class="steam-3" d="M6.4 -1 C5.2 -4.2, 7.2 -6.8, 6.0 -10.2" fill="none" stroke="{tux['steam']}" stroke-width="0.9" stroke-linecap="round"/>
        </g>
      </g>

      <path d="M22 47 C24 44.5, 29 45, 31 48 C28.5 49.5, 23.5 49.5, 22 47 Z" fill="{tux['beak']}"/>
      <path d="M35 47.5 C37 45, 42 45, 44.5 47.8 C42 49.6, 37 49.6, 35 47.5 Z" fill="{tux['beak']}"/>
    </g>

    <!-- 6. Foreground Framing Pine Branches, Fireflies & Rising Embers -->
    <g id="particles">
      <!-- Bottom corner framing pine silhouettes -->
      <path d="M-8 260 L-8 214 L24 230 L12 234 L48 244 L30 248 L72 260 Z" fill="#071713"/>
      <path d="M908 260 L908 212 L874 228 L886 232 L848 244 L866 248 L826 260 Z" fill="#071713"/>

      <!-- Rising campfire embers -->
      <circle class="ember-1" cx="679" cy="204" r="1.3" fill="{fire['inner']}"/>
      <circle class="ember-2" cx="686" cy="201" r="1.1" fill="{fire['mid']}"/>
      <circle class="ember-3" cx="682" cy="198" r="1.4" fill="{fire['inner']}"/>
      <circle class="ember-4" cx="677" cy="207" r="1.0" fill="{fire['outer']}"/>
      <circle class="ember-5" cx="688" cy="205" r="1.2" fill="{fire['mid']}"/>

      <!-- Glowing fireflies -->
{fireflies_markup}
    </g>
  </g>
</svg>
"""


def render_svg(theme: dict) -> str:
    """Dispatch theme tokens to the configured scene renderer."""
    scene = theme.get("scene", DEFAULT_SCENE)
    if scene == "arctic-aurora":
        return _render_arctic_aurora(theme)
    if scene == "alpine-blue-hour":
        return _render_alpine_blue_hour(theme)
    raise ValueError(
        f"Unsupported scene '{scene}'. Expected one of: {', '.join(SCENE_LAYERS)}"
    )


def verify_svg(
    svg_path: Path, max_bytes: int = DEFAULT_MAX_BYTES, scene: str | None = None
) -> dict:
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

    detected_scene = scene or root.attrib.get("data-scene") or DEFAULT_SCENE
    expected_layers = SCENE_LAYERS.get(detected_scene, SCENE_LAYERS[DEFAULT_SCENE])
    found_ids = {elem.attrib["id"] for elem in root.iter() if "id" in elem.attrib}
    missing_layers = [layer for layer in expected_layers if layer not in found_ids]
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
        "scene": detected_scene,
        "bytes": size,
        "max_bytes": max_bytes,
        "layers_found": [layer for layer in expected_layers if layer in found_ids],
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
        "--scene",
        choices=sorted(SCENE_LAYERS),
        default=None,
        help="Optional scene name override for layer validation.",
    )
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
        result = verify_svg(
            args.out, max_bytes=args.max_bytes, scene=theme.get("scene")
        )
        result["theme"] = theme.get("name")
    else:
        result = verify_svg(args.svg, max_bytes=args.max_bytes, scene=args.scene)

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
