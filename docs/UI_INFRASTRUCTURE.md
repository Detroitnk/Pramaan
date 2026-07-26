# UI Infrastructure Guide

This document is the single source of truth for the PRAMAAN UI asset pipeline.
It explains how fonts, icons, and themes are loaded, cached, and recolored at
runtime.

---

## Architecture Overview

```
application.py
     │
     ▼
AssetManager.initialize()        ◄── One-shot coordinator
     ├── FontManager.register_all()
     ├── icons.configure_icon_pack()
     └── AssetValidator.validate()
           └── logs UI Asset Health Report
```

All asset initialization happens **after** `QApplication` is created but
**before** any widgets, themes, or windows are built.

---

## Font Loading (`app/ui/fonts.py`)

### How fonts are loaded

`FontManager` scans `assets/fonts/<family>/` for `.ttf` and `.otf` files and
registers each one with `QFontDatabase.addApplicationFont()`.  After
registration the fonts are available to the QSS engine just like system fonts.

### Font stack priority

```
Segoe UI Variable  →  Segoe UI  →  Inter  →  sans-serif     (UI text)
Cascadia Code  →  JetBrains Mono  →  Consolas  →  monospace  (mono)
```

* **Segoe UI Variable** stays the preferred UI font (native Windows, trusted).
* **Inter** is a bundled fallback for machines that lack Segoe.
* **JetBrains Mono** is used exclusively for hash values, file paths, logs,
  and manifest content.

### How to add a new font

1. Place `.ttf` or `.otf` files in `assets/fonts/<FamilyName>/`.
2. `FontManager` discovers them automatically on next startup.
3. Update `Typography.font_family` or `Typography.mono_family` in
   `app/ui/themes/base.py` if you want the QSS engine to use them.

---

## Icon System (`app/ui/icons.py`)

### Icon resolution order

```
1.  Disk SVG:  assets/icons/<pack>/icons/<name>.svg
                         ▼
2.  Legacy:    _ICON_BODIES dictionary (embedded path data)
                         ▼
3.  Empty:     valid but blank SVG (never raises)
```

### Two-layer cache

| Layer | Key | Stores | Eliminates |
|-------|-----|--------|------------|
| **1 – SVG strings** | `(pack, name)` | Raw SVG XML | Disk I/O |
| **2 – QIcons** | `(pack, name, color, size, dpr)` | Rendered `QIcon` | SVG parsing, recoloring, rasterization |

### Cache invalidation

The cache is **never explicitly cleared** on theme change.  Because the
resolved hex color is part of the Layer 2 key, a palette update naturally
causes misses for the new colors while stale entries are harmlessly unused.
Layer 1 (raw SVG) is color-independent and stays valid across themes.

### Theme recoloring flow

```
ThemeManager.apply()
     │
     ▼
icons.set_palette(primary=..., muted=..., accent=..., ...)
     │
     ▼
Widget repaints → calls make_icon("home", tone="primary")
     │
     ▼
_resolve("primary") → new hex "#B7C0CC"
     │
     ▼
Layer 2 cache miss (new color in key)
     │
     ▼
Layer 1 cache hit (raw SVG already in memory)
     │
     ▼
Recolor SVG string → render QPixmap → cache in Layer 2
```

### How to add a new icon

**If the icon is in the Lucide library:** simply call `make_icon("icon-name")`
in your widget code.  The loader finds the SVG in
`assets/icons/lucide/icons/icon-name.svg`, caches it, and returns a themed
`QIcon`.

**If you need a custom icon:** add the SVG path data to `_ICON_BODIES` in
`icons.py`.  The legacy dictionary serves as a permanent fallback.

### Icon pack support

The architecture supports multiple packs via `configure_icon_pack(pack, root)`.
Currently only `"lucide"` is active.  To add a new pack:

1. Place SVGs in `assets/icons/<pack-name>/icons/`.
2. Set `AssetManager.DEFAULT_ICON_PACK` or pass the pack name to the
   constructor.

---

## Asset Validator (`app/ui/assets.py`)

Runs during startup and produces a health report:

```
╔══════════════════════════════════════╗
║       UI Asset Health Report         ║
╠══════════════════════════════════════╣
║  Icon Pack   : lucide               ║
║  SVG Count   : 1756                 ║
║  Status      : READY                ║
╚══════════════════════════════════════╝
  Fonts:
  ✓ Inter
  ✓ JetBrains Mono
```

The validator **never fixes anything** — it only reports.  Warnings are logged
for missing directories, zero SVGs, or failed font registrations.

---

## PyInstaller Considerations

The spec file (`build/folderhash-desktop.spec`) already bundles the entire
`assets/` directory:

```python
datas=[
    (os.path.join(PROJECT_ROOT, "assets"), "assets"),
    ...
]
```

**No spec changes are needed when adding new fonts or icons.**  Place files
under `assets/fonts/` or `assets/icons/` and they ship automatically.

At runtime, `app/platform/resources.py` resolves paths correctly for both
source and PyInstaller one-dir bundles via `sys._MEIPASS`.

---

## High DPI

* **Icons**: `QSvgRenderer` rasterizes to the exact device-pixel size.  The
  `devicePixelRatio` is included in the Layer 2 cache key so icons are
  rendered at the correct density per monitor.
* **Fonts**: Qt handles DPI scaling natively for registered fonts.

---

## Files

| File | Role |
|------|------|
| `app/ui/assets.py` | AssetManager coordinator + AssetValidator |
| `app/ui/fonts.py` | FontManager (QFontDatabase registration) |
| `app/ui/icons.py` | Icon loader, two-layer cache, theme tinting |
| `app/ui/themes/base.py` | Typography tokens (font stacks, sizes, weights) |
| `app/platform/resources.py` | Asset path resolution (source + PyInstaller) |
