# Lightweight Animated GitHub Banner Prompt Template

Use this template to generate self-contained, pure CSS-animated SVG banners for your GitHub profile `README.md`. Because GitHub strips JavaScript from README embeds, this structure enforces pure SVG + CSS `@keyframes` so your animations work reliably across browsers and themes while staying ultra-lightweight.

---

## 📋 Master Prompt Template

Copy the block below and replace the `[BRACKETED PLACEHOLDERS]` with your desired scene details:

```text
Create a complete, self-contained animated SVG banner (viewBox="0 0 [WIDTH e.g. 900] [HEIGHT e.g. 260]", rounded corners rx="14") designed for a GitHub profile README. Output ONLY valid, raw SVG code with embedded CSS animations—no JavaScript, no external fonts or images, and keep the total file size lightweight (under 30 KB).

### Visual Composition (Back-to-Front Layers)
1. **Sky / Backdrop:** [Describe sky/background gradient hex codes, e.g., A deep midnight-blue linear gradient (#040711 to #0d1b36) filled with 25–35 crisp vector stars of varying sizes.]
2. **Atmospheric / Sky Effects:** [Describe dynamic sky elements, e.g., Two overlapping, flowing translucent aurora ribbon paths sweeping across the upper sky using emerald (#00ff9d), cyan (#00d2ff), and violet (#9d4edd) gradients with a subtle `<feGaussianBlur>` filter.]
3. **Midground / Horizon:** [Describe distant terrain, cityscape, or horizon, e.g., Layered minimalist silhouettes of jagged snow-capped peaks in muted indigo-slate (#132240).]
4. **Foreground & Focal Subject:** Positioned on the [LEFT / RIGHT / CENTER] third of the scene so the sky remains open:
   - [Focal Element 1, e.g., A small cozy geometric A-frame tent with a warm amber interior glow (#ffb703).]
   - [Focal Element 2, e.g., A crackling campfire built from crossed logs with layered orange/yellow flame paths.]
   - [Main Character / Mascot, e.g., A clean vector illustration of Tux (the Linux penguin) wearing a red knit beanie, sitting on a log holding a steaming mug.]
5. **Foreground Particles / Ambient Details:** [Describe floating particles, weather, or foreground framing, e.g., 20–30 small white circular snowflakes scattered at varying depths across the scene.]
6. **Optional Text Overlay:** [Keep or delete this line: Add clean, crisp monospace text on the opposite side of the focal subject reading "[YOUR NAME / HANDLE]" in bold and "[YOUR TAGLINE / ROLE]" underneath in muted light gray.]

### Animation Requirements (Pure CSS `@keyframes`)
- **[Primary Sky/Backdrop Motion]:** [e.g., Gentle horizontal wave drift, subtle scale/skew morphing, and slow opacity pulsing (8s–12s ease-in-out infinite alternate).]
- **[Focal Light/Action Motion]:** [e.g., Soft flickering flame scale/opacity (1.2s–1.8s infinite alternate) and tiny glowing embers drifting upward and fading out.]
- **[Character/Object Subtle Motion]:** [e.g., Subtle cozy breathing motion on the character and gentle rising wisps of steam from the mug.]
- **[Ambient Particles/Stars Motion]:** [e.g., Staggered star twinkling (2s–4s infinite alternate) and seamless downward snowfall with slight horizontal sway (6s–10s linear infinite).]
- Include `@media (prefers-reduced-motion: reduce)` to pause animations gracefully.

### Code Quality
Organize elements into clean, labeled `<g id="...">` layers (`backdrop`, `sky-effects`, `midground`, `foreground`, `subject`, `particles`, `typography`) with tidy, optimized path coordinates so the file stays compact and easy to edit.
```

---

## 🎨 Quick Theme Presets (Mix & Match)

Swap the placeholders above with any of these combinations for completely different vibes:

| Theme Idea | Backdrop & Sky | Midground & Foreground | Focal Subject | Particles & Motion |
| :--- | :--- | :--- | :--- | :--- |
| **Cyberpunk Rooftop** | Deep purple-black (`#090418` to `#1a0b38`) + glowing synthwave grid horizon & neon holographic billboards | Minimalist dark skyscraper silhouettes with lit windows | A hooded developer silhouette sitting on a rooftop ledge with a glowing laptop & neon coffee cup | Drifting rain streaks + flickering neon signs & blinking cursor |
| **Cozy Lo-Fi Desk** | Sunset dusk gradient (`#1e1338` to `#ff7b54`) visible through a large studio window | City skyline outside the window + indoor potted plants & bookshelves | A warm desk setup with dual monitors displaying code, a mechanical keyboard, and a sleeping cat | Floating dust motes in sunbeams + gentle monitor glow & cat tail sway |
| **Retro Space Explorer** | Pitch-black cosmos (`#020308`) + colorful nebula clouds (`#3a0ca3`, `#f72585`) & ringed planet | Cratered moon surface in cool silver-gray (`#4a5568` to `#cbd5e0`) | A retro-futuristic rocket ship landed beside a planted flag & small rover | Twinkling stars + drifting shooting stars & gentle thruster idle pulse |
| **Zen Bamboo Forest** | Soft misty twilight teal (`#081c15` to `#1b4332`) with diffused moonlight rays | Layered bamboo stalks and distant misty hills | A stone lantern (`toro`) glowing warmly beside a tranquil koi pond & wooden bridge | Glowing fireflies drifting upward + gentle water ripples & swaying bamboo |

---

## 🚀 GitHub Deployment Checklist

1. **Save the SVG:** Save the generated raw SVG output as `banner.svg` (or any `.svg` filename) inside your GitHub profile repository (`username/username`).
2. **Test Locally:** Open `banner.svg` directly in Chrome, Firefox, or Safari to verify that all CSS animations loop smoothly and text aligns properly.
3. **Embed in `README.md`:**
   ```markdown
   ![Profile Banner](./banner.svg)
   ```
4. **Keep It Crisp:** Stick to `viewBox="0 0 900 260"` or `viewBox="0 0 1000 300"`—these aspect ratios fit GitHub's desktop and mobile README containers without awkward cropping.