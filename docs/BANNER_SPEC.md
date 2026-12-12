# Arctic Aurora Profile Banner — Technical Spec Sheet

**Asset:** [`assets/banner.svg`](../assets/banner.svg)  
**Generator & Verifier:** [`scripts/banner_pipeline.py`](../scripts/banner_pipeline.py)  
**Theme Schema:** [`themes/schema.json`](../themes/schema.json)  
**Presets:** [`themes/arctic-aurora.json`](../themes/arctic-aurora.json), [`themes/ember-ridge.json`](../themes/ember-ridge.json), [`themes/alpine-blue-hour.json`](../themes/alpine-blue-hour.json)  
**CI Workflow:** [`.github/workflows/banner-ci.yml`](../.github/workflows/banner-ci.yml)  
**Target Platform:** GitHub Profile `README.md` (`<img>` embed)  
**Budget:** `<= 30,720` bytes (30 KB)

---

## 1. Design Constraints & Compliance

| Requirement | Specification | Rationale |
|---|---|---|
| **Canvas / Aspect** | `viewBox="0 0 900 260"`, `rx="14"` | Wide, compact header fits above the fold with GitHub's native contribution calendar visible below |
| **Runtime Dependencies** | None (0 external fonts, images, or scripts) | GitHub serves profile SVGs inside `<img>` tags with strict Content Security Policy (CSP), blocking `<script>` and external fetches |
| **Animation Engine** | Pure embedded CSS `@keyframes` inside `<style><![CDATA[...]]></style>` | Executes natively in `image/svg+xml` across modern browsers without JS |
| **Accessibility** | `role="img"`, descriptive `aria-label`, `@media (prefers-reduced-motion: reduce)` | Screen-reader friendly and gracefully pauses all motion (`animation-play-state: paused !important`) for motion-sensitive users |
| **File Size Budget** | `<= 30 KB` | Fast first paint on profile load without CDN caching delays |

---

## 2. System Architecture

The asset is structured as a **self-contained declarative vector compositor** split into three logical stages inside a single XML document:

```text
┌──────────────────────────────────────────────────────────┐
│ <defs> Resource Pool                                     │
│  ├─ <clipPath id="card-clip">       (Rounded 14px mask)  │
│  ├─ Linear & Radial Gradients       (Sky, Aurora, Glows) │
│  ├─ SVG Filters (<feGaussianBlur>)  (Aurora softness)    │
│  └─ <style><![CDATA[...]]></style>  (CSS Keyframe Engine)│
├──────────────────────────────────────────────────────────┤
│ <g clip-path="url(#card-clip)"> Composited Scene Stack   │
│  1. #sky        → Midnight linear gradient backdrop      │
│  2. #stars      → Deterministic vector stars + sparkles  │
│  3. #aurora     → 3 blurred translucent ribbon paths     │
│  4. #mountains  → Far peaks, ridge highlights, foothills │
│  5. #snow-plain → 2 snowdrifts + fire light pool         │
│  6. #campsite   → #tent (amber glow) + #campfire + embers│
│  7. #tux        → #tux-log + breathing Tux + #mug steam  │
│  8. #snowfall   → Deterministic pre-seeded falling snow  │
└──────────────────────────────────────────────────────────┘
```

### Key Architectural Choices
- **`transform-box: fill-box` + explicit `transform-origin`:** SVG elements normally calculate transform origins relative to the root `(0, 0)` viewport rather than the element's own bounding box. Setting `transform-box: fill-box` ensures stars scale around their center and flames flicker from `center bottom`.
- **Negative `animation-delay` pre-seeding:** Snowflakes start above the top edge (`cy="-6"` to `"-12"`) with staggered negative delays so snowfall appears mid-flight immediately upon page load.
- **Deterministic seeded particles:** `banner_pipeline.py` uses `random.Random(seed)` from `particles.seed` so builds are 100% reproducible across local machines, CI, and AI agents.
- **Focal-point composition:** Heavy foreground geometry (`#campsite`, `#tux`) is anchored in the right third (`x ≈ 578–854`), leaving the left two-thirds open so `#aurora` sweeps uninterrupted across the sky.

---

## 3. Layer & Color Token Specification

| Z-Order | Layer ID | Key Elements | Default Tokens (`arctic-aurora`) |
|---|---|---|---|
| **1** | `sky` | Full-bleed sky `<rect>` | `#040711` → `#081227` → `#0d1b36` |
| **2** | `stars` | `<circle>` stars + 2 `<path>` sparkles | `#eaf3ff` |
| **3** | `aurora` | 3 `<path>` ribbons + `aurora-blur` (`σ=8`) & `aurora-blur-soft` (`σ=14`) | `#00ff9d`, `#00d2ff`, `#9d4edd` |
| **4** | `mountains` | Far jagged peaks, moonlight ridges, midground foothills | `#132240`, `#3a5683`, `#1a2e52` |
| **5** | `snow-plain` | Back & front Bezier snowdrifts, radial fire reflection ellipse | `#b8cce4` → `#eef6ff`, `#ffb703` |
| **6** | `campsite` | `#tent` (roof, flaps, guy line, amber doorway) & `#campfire` (5 stones, 2 logs, 3 flames, 4 embers) | `#1c3054`, `#274372`, `#ffe599` → `#fb8500`, `#ff6d00`, `#ff9e00`, `#ffe169` |
| **7** | `tux` | `#tux-log`, body/belly, eyes, beak, `#tux-beanie`, `#mug` + steam, webbed feet | `#121724`, `#f4f8fc`, `#ff9f1c`, `#d62828`, `#e63946` |
| **8** | `snowfall` | Depth-varied `<circle>` flakes (`r=1.1` to `2.2`) | `#ffffff` |

---

## 4. Animation & Timing Matrix

| Class / Target | Keyframe | Properties Animated | Duration & Easing |
|---|---|---|---|
| `.s1` – `.s4` | `twinkle` | `opacity` (`0.25 ↔ 1`), `scale` (`0.75 ↔ 1.18`) | `2.4s–3.8s ease-in-out infinite alternate` |
| `.aurora-1`, `.aurora-2` | `auroraWaveA`, `auroraWaveB` | `translate`, `scaleY`, `skewX`, `opacity` | `9s` / `11.5s ease-in-out infinite alternate` |
| `.tent-glow` | `tentPulse` | `opacity` (`0.82 ↔ 1`) | `2.4s ease-in-out infinite alternate` |
| `.fire-pool` | `firePool` | `scale` (`0.94 ↔ 1.07`), `opacity` | `1.5s ease-in-out infinite alternate` |
| `.flame-outer`, `.flame-mid`, `.flame-inner` | `flameOuter`, `flameMid`, `flameInner` | `scale(x, y)`, `skewX`, `opacity` | `1.2s–1.6s ease-in-out infinite alternate` |
| `.ember-1` – `.ember-4` | `emberRise` | `translate(x, -38px)`, `scale`, `opacity` | `2.1s–3.2s ease-out infinite` |
| `.tux-breathe` | `tuxBreathe` | `translateY(-0.8px)`, `scaleY(1.02)` | `3.6s ease-in-out infinite alternate` |
| `.steam-1` – `.steam-3` | `steamRise` | `translate(x, -20px)`, `scale`, `opacity` | `2.6s–3.2s ease-in-out infinite` |
| `.flake-a`, `.flake-b`, `.flake-c` | `snowA`, `snowB`, `snowC` | `translate(±sway, 280px)`, `opacity` | `6.5s` / `8.2s` / `9.6s linear infinite` |

---

## 5. Production Pipeline & AI / MCP Harness Usage

The repository ships a zero-dependency Python 3 pipeline (`scripts/banner_pipeline.py`) that any developer, CI job, or AI agent / MCP harness can invoke directly.

### Build a Banner from Theme Tokens
```bash
python3 scripts/banner_pipeline.py build \
  --theme themes/arctic-aurora.json \
  --out assets/banner.svg \
  --json
```

Try an alternate theme preset (e.g., `ember-ridge`):
```bash
python3 scripts/banner_pipeline.py build \
  --theme themes/ember-ridge.json \
  --out /tmp/ember-ridge.svg \
  --json
```

### Verify an Existing SVG Against Quality & CSP Gates
```bash
python3 scripts/banner_pipeline.py verify \
  --svg assets/banner.svg \
  --json
```

**Verification Gates Enforced:**
1. **Byte Budget:** `size <= 30,720` bytes (configurable via `--max-bytes`).
2. **XML Well-Formedness:** Valid XML parse via `xml.etree.ElementTree`.
3. **Accessibility:** Requires `viewBox`, `role="img"`, `aria-label`, and `@media (prefers-reduced-motion: reduce)`.
4. **Layer Integrity:** Requires all 8 semantic `<g id="...">` layers (`sky`, `stars`, `aurora`, `mountains`, `snow-plain`, `campsite`, `tux`, `snowfall`).
5. **GitHub CSP Safety:** Rejects `<script>`, `<foreignObject>`, inline `on*=` handlers, `javascript:` URIs, and external `http(s)://` URLs.

### AI / MCP Harness Contract
To generate a custom banner in another project using an AI agent or MCP tool:
1. Read `themes/schema.json` for valid token keys and hex color formats.
2. Write or modify a theme JSON file (or adjust `palette`, `particles.seed`, `particles.starCount`, `particles.snowCount`).
3. Run `python3 scripts/banner_pipeline.py build --theme <theme.json> --out <output.svg> --json`.
4. Check `"ok": true` in the JSON stdout before embedding `<output.svg>`.
