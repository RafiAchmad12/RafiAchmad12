# Animated GitHub Profile SVG Banner — Architecture & Pipeline Spec

**Gallery Directory:** [`assets/`](../assets/) (non-destructive; all generated banners are preserved)  
**Active Banner:** [`assets/alpine-blue-hour.svg`](../assets/alpine-blue-hour.svg) (referenced by [`README.md`](../README.md))  
**Pipeline CLI:** [`scripts/banner_pipeline.py`](../scripts/banner_pipeline.py)  
**One-Shot Prompt Template:** [`docs/BANNER_PROMPT.md`](./BANNER_PROMPT.md)  
**Prompt Spec Schema:** [`themes/schema.json`](../themes/schema.json)  
**CI Workflow:** [`.github/workflows/banner-ci.yml`](../.github/workflows/banner-ci.yml)  
**Byte Budget:** `<= 30,720` bytes (30 KB) per SVG

---

## 1. Design Constraints & Compliance

| Requirement | Specification | Rationale |
|---|---|---|
| **Canvas / Aspect** | `viewBox="0 0 900 260"`, `rx="14"` | Wide, compact header fits above the fold with GitHub's native contribution calendar visible below |
| **Runtime Dependencies** | None (0 external fonts, images, or scripts) | GitHub serves profile SVGs inside `<img>` tags with strict Content Security Policy (CSP), blocking `<script>` and external fetches |
| **Animation Engine** | Pure embedded CSS `@keyframes` inside `<style><![CDATA[...]]></style>` | Executes natively in `image/svg+xml` across modern browsers without JS |
| **Accessibility** | `role="img"`, descriptive `aria-label`, `@media (prefers-reduced-motion: reduce)` | Screen-reader friendly and gracefully pauses motion (`animation-play-state: paused !important`) |
| **File Size Budget** | `<= 30 KB` per asset | Fast first paint on profile load without CDN caching delays |

---

## 2. Scene-Agnostic Architecture

Instead of hardcoding specific scene geometry in code, the pipeline separates **prompt generation**, **AI vector synthesis**, **CSS-safe optimization/verification**, and **non-destructive gallery switching**:

```text
themes/<slug>.json ──▶ [1. prompt] ──▶ One-Shot Prompt (docs/BANNER_PROMPT.md)
                                                │
                                                ▼ (AI / MCP generates raw SVG)
README.md ◀── [4. use] ◀── assets/<slug>.svg ◀── [2. ingest + 3. verify]
                             (Gallery kept intact)
```

### Canonical Layer Stack (`docs/BANNER_PROMPT.md`)
Every generated banner follows the back-to-front `<g id="...">` compositor pattern:
1. `backdrop` / `sky` — Full-bleed gradient + background stars/celestial accents
2. `sky-effects` / `aurora` / `mist` — Translucent glows, mist, haze, or weather gradients
3. `midground` / `mountains` / `forest` — Distant silhouettes, terrain, or skyline
4. `foreground` / `clearing` / `campsite` — Ground plane, props, and ambient lighting pools
5. `subject` / `tux` — Focal character or centerpiece in the target third
6. `particles` / `snowfall` — Drifting fireflies, rain, snow, embers, or corner framing
7. `typography` *(optional)* — Crisp monospace handle/tagline on the opposite side

---

## 3. Gallery & CLI Reference (`scripts/banner_pipeline.py`)

### List All Preserved Banners
```bash
python3 scripts/banner_pipeline.py gallery
```

### Switch Active Banner in `README.md` (Zero Deletions)
```bash
python3 scripts/banner_pipeline.py use --name arctic-aurora
```

### Compile a One-Shot Prompt from a Theme Spec
```bash
python3 scripts/banner_pipeline.py prompt --spec themes/cyberpunk-rooftop.json --json
```

### Ingest Raw SVG from AI / MCP Output
Strips accidental markdown fences, runs CSS-safe optimization (removing comments & redundant whitespace while preserving `<style>` keyframes and IDs), runs all quality/CSP gates, and writes `assets/<slug>.svg` without modifying other gallery files:
```bash
python3 scripts/banner_pipeline.py ingest --in /tmp/generated.svg --name cyberpunk-rooftop --activate --json
```

### Verify All Gallery Assets (CI & Local Gate)
```bash
python3 scripts/banner_pipeline.py verify --all --json
```

**Verification Gates Enforced:**
1. **Byte Budget:** `size <= 30,720` bytes (configurable via `--max-bytes`).
2. **XML Well-Formedness:** Valid XML parse via `xml.etree.ElementTree`.
3. **Accessibility:** Requires `viewBox`, `role="img"`, `aria-label`, and `@media (prefers-reduced-motion: reduce)`.
4. **Layer Structure:** Requires at least 4 labeled `<g id="...">` groups.
5. **GitHub CSP Safety:** Rejects `<script>`, `<foreignObject>`, inline `on*=` handlers, `javascript:`, and external `http(s)://` URLs.
