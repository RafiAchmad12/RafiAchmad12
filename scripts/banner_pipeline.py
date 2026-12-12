#!/usr/bin/env python3
"""Scene-agnostic SVG banner pipeline for AI/MCP harnesses and GitHub profiles.

Provides a lightweight, zero-dependency workflow around the one-shot prompt
template in docs/BANNER_PROMPT.md without hardcoding any scene geometry:

  1. prompt   - Compile a one-shot prompt from a scene-agnostic theme spec JSON.
  2. ingest   - Extract raw SVG from AI/file/stdin, CSS-safely optimize it,
                verify all CSP/a11y/size gates, and store it in assets/.
  3. verify   - Validate one SVG (or the entire assets/ gallery) against gates.
  4. gallery  - List all preserved banner assets and show the active one.
  5. use      - Switch README.md to any banner in assets/ without deleting others.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
ASSETS_DIR = ROOT_DIR / "assets"
README_PATH = ROOT_DIR / "README.md"
DEFAULT_MAX_BYTES = 30720
MIN_LAYER_GROUPS = 4

CANONICAL_LAYERS = (
    "backdrop",
    "sky-effects",
    "midground",
    "foreground",
    "subject",
    "particles",
)


def extract_svg(raw_text: str) -> str:
    """Strip markdown code fences or stray prose and return raw <svg>...</svg>."""
    cleaned = raw_text.strip()
    fence_match = re.search(
        r"```(?:svg|xml|html)?\s*(<svg\b.*?</svg>)\s*```",
        cleaned,
        flags=re.DOTALL | re.IGNORECASE,
    )
    if fence_match:
        return fence_match.group(1).strip()

    svg_match = re.search(r"(<svg\b.*?</svg>)", cleaned, flags=re.DOTALL | re.IGNORECASE)
    if svg_match:
        return svg_match.group(1).strip()

    raise ValueError("No <svg>...</svg> root element found in input.")


def optimize_svg(svg_text: str) -> str:
    """Apply CSS-safe size optimization without altering IDs or @keyframes."""
    # Preserve <style> blocks verbatim except trimming blank lines
    style_blocks: list[str] = []

    def _stash_style(match: re.Match[str]) -> str:
        block = match.group(0)
        lines = [line.strip() for line in block.splitlines() if line.strip()]
        style_blocks.append("\n".join(lines))
        return f"__STYLE_BLOCK_{len(style_blocks) - 1}__"

    working = re.sub(
        r"<style\b[^>]*>.*?</style>",
        _stash_style,
        svg_text,
        flags=re.DOTALL | re.IGNORECASE,
    )

    # Remove XML comments and collapse inter-tag whitespace
    working = re.sub(r"<!--.*?-->", "", working, flags=re.DOTALL)
    working = re.sub(r">\s+<", ">\n<", working)
    lines = [line.strip() for line in working.splitlines() if line.strip()]
    working = "\n".join(lines) + "\n"

    for idx, block in enumerate(style_blocks):
        working = working.replace(f"__STYLE_BLOCK_{idx}__", block)

    return working


def verify_svg(svg_path: Path, max_bytes: int = DEFAULT_MAX_BYTES) -> dict:
    """Validate XML, byte budget, CSP safety, a11y, and semantic <g id> layers."""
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
        return {
            "ok": False,
            "path": str(svg_path),
            "bytes": size,
            "max_bytes": max_bytes,
            "errors": [f"Invalid XML: {exc}"],
        }

    if not root.tag.endswith("svg"):
        errors.append(f"Root element must be <svg>, got {root.tag}")

    for attr in ("viewBox", "role", "aria-label"):
        if not root.attrib.get(attr, "").strip():
            errors.append(f"Missing required <svg> attribute: {attr}")

    group_ids = [
        elem.attrib["id"]
        for elem in root.iter()
        if elem.tag.endswith("g") and elem.attrib.get("id", "").strip()
    ]
    if len(group_ids) < MIN_LAYER_GROUPS:
        errors.append(
            f"Expected at least {MIN_LAYER_GROUPS} labeled <g id='...'> layers, found {len(group_ids)}"
        )

    text_no_xmlns = text.replace("http://www.w3.org/2000/svg", "")
    csp_checks = (
        (r"<\s*script\b", "Disallowed <script> element"),
        (r"<\s*foreignObject\b", "Disallowed <foreignObject> element"),
        (r"\bon[a-z]+\s*=", "Disallowed inline event handler (on*=)"),
        (r"javascript:", "Disallowed javascript: URI"),
        (r"https?://", "Disallowed external http(s):// reference"),
    )
    for pattern, msg in csp_checks:
        if re.search(pattern, text_no_xmlns, flags=re.IGNORECASE):
            errors.append(msg)

    if "prefers-reduced-motion" not in text:
        errors.append("Missing @media (prefers-reduced-motion: reduce) rule")

    return {
        "ok": len(errors) == 0,
        "path": str(svg_path),
        "viewBox": root.attrib.get("viewBox", ""),
        "bytes": size,
        "max_bytes": max_bytes,
        "layers": group_ids,
        "errors": errors,
    }


def compile_prompt(spec: dict) -> str:
    """Compile a scene-agnostic theme spec JSON into the Master Prompt Template."""
    canvas = spec.get("canvas", {})
    width = canvas.get("width", 900)
    height = canvas.get("height", 260)
    rx = canvas.get("rx", 14)

    layers = spec.get("layers", {})
    motions = spec.get("animations", {})
    focal = spec.get("focalPosition", "RIGHT")
    typography = layers.get("typography")

    typo_line = (
        f"\n6. **Text Overlay:** {typography}"
        if typography
        else ""
    )
    layer_ids = ", ".join(
        f"`{name}`"
        for name in (
            *CANONICAL_LAYERS,
            *(("typography",) if typography else ()),
        )
    )

    motion_lines = "\n".join(
        f"- **{key}:** {desc}" for key, desc in motions.items()
    )

    return (
        f'Create a complete, self-contained animated SVG banner (viewBox="0 0 {width} {height}", '
        f'rounded corners rx="{rx}") designed for a GitHub profile README. Output ONLY valid, raw SVG code '
        f"with embedded CSS animations—no JavaScript, no external fonts or images, and keep the total file size "
        f"lightweight (under 30 KB).\n\n"
        f"### Visual Composition (Back-to-Front Layers)\n"
        f"1. **Sky / Backdrop:** {layers['backdrop']}\n"
        f"2. **Atmospheric / Sky Effects:** {layers['skyEffects']}\n"
        f"3. **Midground / Horizon:** {layers['midground']}\n"
        f"4. **Foreground & Focal Subject:** Positioned on the {focal} third of the scene so the sky remains open:\n"
        f"   - {layers['foreground']}\n"
        f"   - {layers['subject']}\n"
        f"5. **Foreground Particles / Ambient Details:** {layers['particles']}{typo_line}\n\n"
        f"### Animation Requirements (Pure CSS `@keyframes`)\n"
        f"{motion_lines}\n"
        f"- Include `@media (prefers-reduced-motion: reduce)` to pause animations gracefully.\n\n"
        f"### Code Quality\n"
        f"Organize elements into clean, labeled `<g id=\"...\">` layers ({layer_ids}) "
        f"with tidy, optimized path coordinates and `role=\"img\"` + `aria-label` so the file stays compact and easy to edit.\n"
    )


def active_readme_asset(readme_path: Path = README_PATH) -> str | None:
    """Return the currently referenced SVG filename in README.md, if any."""
    if not readme_path.exists():
        return None
    match = re.search(r"assets/([a-zA-Z0-9._-]+\.svg)", readme_path.read_text(encoding="utf-8"))
    return match.group(1) if match else None


def switch_readme_asset(svg_name: str, readme_path: Path = README_PATH) -> Path:
    """Point README.md at assets/<svg_name> without deleting other gallery SVGs."""
    slug = svg_name[:-4] if svg_name.endswith(".svg") else svg_name
    target = ASSETS_DIR / f"{slug}.svg"
    check = verify_svg(target)
    if not check["ok"]:
        raise ValueError(f"Cannot activate {target}: {'; '.join(check['errors'])}")

    content = (
        '<div align="center">\n'
        f'  <img src="./assets/{slug}.svg" alt="Rafi Achmad" width="100%" />\n'
        "</div>\n"
    )
    readme_path.write_text(content, encoding="utf-8")
    return target


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Scene-agnostic animated SVG banner pipeline and gallery manager."
    )
    sub = parser.add_subparsers(dest="command", required=True)

    prompt_p = sub.add_parser("prompt", help="Compile a one-shot prompt from a theme spec JSON.")
    prompt_p.add_argument("--spec", type=Path, required=True, help="Path to theme spec JSON.")
    prompt_p.add_argument("--json", action="store_true", help="Emit JSON payload for MCP/harnesses.")

    ingest_p = sub.add_parser("ingest", help="Extract, optimize, verify, and save raw SVG to gallery.")
    ingest_p.add_argument("--in", dest="input_path", required=True, help="Input file or '-' for stdin.")
    ingest_p.add_argument("--name", required=True, help="Gallery slug (saved as assets/<name>.svg).")
    ingest_p.add_argument("--no-optimize", action="store_true", help="Skip whitespace/comment trimming.")
    ingest_p.add_argument("--activate", action="store_true", help="Switch README.md to this banner.")
    ingest_p.add_argument("--max-bytes", type=int, default=DEFAULT_MAX_BYTES)
    ingest_p.add_argument("--json", action="store_true")

    verify_p = sub.add_parser("verify", help="Verify an SVG or all SVGs in assets/.")
    verify_target = verify_p.add_mutually_exclusive_group(required=True)
    verify_target.add_argument("--svg", type=Path, help="Single SVG file to verify.")
    verify_target.add_argument("--all", action="store_true", help="Verify every SVG in assets/.")
    verify_p.add_argument("--max-bytes", type=int, default=DEFAULT_MAX_BYTES)
    verify_p.add_argument("--json", action="store_true")

    gallery_p = sub.add_parser("gallery", help="List all preserved banner assets in assets/.")
    gallery_p.add_argument("--json", action="store_true")

    use_p = sub.add_parser("use", help="Switch README.md to an existing asset in assets/.")
    use_p.add_argument("--name", required=True, help="Asset slug or filename inside assets/.")
    use_p.add_argument("--json", action="store_true")

    args = parser.parse_args(argv)

    if args.command == "prompt":
        spec = json.loads(args.spec.read_text(encoding="utf-8"))
        prompt_text = compile_prompt(spec)
        if args.json:
            print(json.dumps({
                "name": spec["name"],
                "outputPath": f"assets/{spec['name']}.svg",
                "prompt": prompt_text,
            }, indent=2))
        else:
            print(prompt_text)
        return 0

    if args.command == "ingest":
        raw = sys.stdin.read() if args.input_path == "-" else Path(args.input_path).read_text(encoding="utf-8")
        svg_text = extract_svg(raw)
        if not args.no_optimize:
            svg_text = optimize_svg(svg_text)

        slug = args.name[:-4] if args.name.endswith(".svg") else args.name
        out_path = ASSETS_DIR / f"{slug}.svg"
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(svg_text, encoding="utf-8")

        result = verify_svg(out_path, max_bytes=args.max_bytes)
        if result["ok"] and args.activate:
            switch_readme_asset(slug)
            result["activated"] = True
        if args.json:
            print(json.dumps(result, indent=2))
        else:
            status = "PASS" if result["ok"] else "FAIL"
            print(f"[{status}] {out_path} ({result['bytes']} / {result['max_bytes']} bytes)")
            for err in result["errors"]:
                print(f"  - {err}", file=sys.stderr)
        return 0 if result["ok"] else 1

    if args.command == "verify":
        targets = sorted(ASSETS_DIR.glob("*.svg")) if args.all else [args.svg]
        results = [verify_svg(path, max_bytes=args.max_bytes) for path in targets]
        all_ok = bool(results) and all(r["ok"] for r in results)
        if args.json:
            payload = results[0] if not args.all else {"ok": all_ok, "assets": results}
            print(json.dumps(payload, indent=2))
        else:
            for r in results:
                status = "PASS" if r["ok"] else "FAIL"
                print(f"[{status}] {r['path']} ({r['bytes']} / {r['max_bytes']} bytes)")
                for err in r["errors"]:
                    print(f"  - {err}", file=sys.stderr)
        return 0 if all_ok else 1

    if args.command == "gallery":
        active = active_readme_asset()
        items = []
        for path in sorted(ASSETS_DIR.glob("*.svg")):
            info = verify_svg(path)
            info["active"] = path.name == active
            items.append(info)
        if args.json:
            print(json.dumps({"active": active, "assets": items}, indent=2))
        else:
            for item in items:
                mark = "*" if item["active"] else " "
                status = "PASS" if item["ok"] else "FAIL"
                print(f"{mark} [{status}] {Path(item['path']).name:<24} {item['bytes']:>6} B  {item.get('viewBox', '')}")
        return 0

    if args.command == "use":
        target = switch_readme_asset(args.name)
        if args.json:
            print(json.dumps({"ok": True, "active": target.name, "readme": str(README_PATH)}, indent=2))
        else:
            print(f"Active banner switched to ./assets/{target.name} in README.md")
        return 0

    return 1


if __name__ == "__main__":
    raise SystemExit(main())
