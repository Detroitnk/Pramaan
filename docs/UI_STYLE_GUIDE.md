# UI Style Guide

The definitive design reference for PRAMAAN's visual system.

Every design token is defined **once** in ``app/ui/themes/base.py``. Theme-specific
values (colors) live in ``dark.py`` / ``light.py``. The ``ThemeManager`` compiles
tokens into a Qt stylesheet at runtime. No widget should contain hardcoded font
sizes, colors, spacing values, or font-family references.

---

## Typography

### Font Stacks

| Stack | Fonts | Usage |
|-------|-------|-------|
| **Primary** | Segoe UI Variable → Segoe UI → Inter → sans-serif | All UI text |
| **Monospace** | Cascadia Code → JetBrains Mono → SF Mono → Consolas → monospace | Hashes, paths, logs, manifests |

Windows system fonts (Segoe UI) are preferred. Bundled fonts (Inter, JetBrains
Mono) are registered at startup by ``FontManager`` as fallbacks.

### Type Scale

| Role | Size (px) | Weight | QSS Property | Usage |
|------|-----------|--------|--------------|-------|
| `display` | 28 | 700 (Bold) | `role="display"` | Hero metrics, large stat numbers |
| `h1` | 22 | 700 (Bold) | `role="h1"` | Page titles |
| `h2` | 17 | 600 (Semibold) | `role="h2"` | Section titles |
| `h3` | 15 | 600 (Semibold) | `role="h3"` | Card headers, sidebar headings |
| `title` | 14 | 600 (Semibold) | `role="title"` | Prominent inline labels |
| `body` | 13 | 400 (Regular) | *(default)* | Standard UI text |
| `bodyStrong` | 13 | 600 (Semibold) | `role="bodyStrong"` | Emphasized body text |
| `caption` | 11 | 500 (Medium) | `role="caption"` | Table headers, secondary labels |
| `overline` | 10 | 600 (Semibold) | `role="overline"` | Section labels (uppercase, spaced) |
| `mono` | 12 | 400 (Regular) | `role="mono"` | Hash values, file paths, logs |
| `stat` | 28 | 700 (Bold) | `role="stat"` | Dashboard stat numbers |

### Rules

- **Never reference a font family in widget code.** Use `role="mono"` and the
  QSS engine applies the correct family.
- The type scale adjusts globally via the Settings font-size slider; all sizes
  shift by the same delta.

---

## Colors

Colors are **theme-specific** — they differ between light and dark mode.

### Surface Hierarchy

| Token | Light | Dark | Usage |
|-------|-------|------|-------|
| `bg_app` | `#F5F6F8` | `#0D1117` | Window backdrop |
| `bg_surface` | `#FFFFFF` | `#161B22` | Cards, panels |
| `bg_subtle` | `#F0F2F5` | `#1C222B` | Inputs, zebra rows |
| `bg_hover` | `#E9ECF0` | `#232B35` | Hover state |
| `bg_active` | `#DEE2E8` | `#2B3440` | Pressed state |
| `bg_elevated` | `#FFFFFF` | `#1C222B` | Menus, tooltips |

### Text

| Token | Light | Dark |
|-------|-------|------|
| `text_primary` | `#161A20` | `#F2F4F7` |
| `text_secondary` | `#4B5563` | `#B7C0CC` |
| `text_muted` | `#69707C` | `#7C8798` |
| `text_on_accent` | `#FFFFFF` | `#052A22` |

### Accent

| Token | Light | Dark |
|-------|-------|------|
| `accent` | `#0C7A61` | `#2EDCB4` |
| `accent_hover` | `#0A6552` | `#59E6C4` |
| `accent_subtle` | `#E3F5EF` | `#132A24` |

### Status

| Role | Color | Background |
|------|-------|------------|
| Success | `#16a34a` | `#dcfce7` (light) / `#122B1F` (dark) |
| Warning | `#d97706` | `#fef3c7` / `#2E2411` |
| Error | `#dc2626` | `#fee2e2` / `#301619` |
| Info | `#2563eb` | `#dbeafe` / `#132239` |

---

## Spacing

### Primitive Scale

| Token | px | Usage |
|-------|-----|-------|
| `xs` | 4 | Minimal gaps, icon padding |
| `sm` | 8 | Tight gaps, checkbox spacing |
| `md` | 12 | Default inter-element gap |
| `lg` | 16 | Section gaps |
| `xl` | 24 | Major section spacing |
| `xxl` | 32 | Page-level spacing |
| `xxxl` | 48 | Hero areas |

### Semantic Layout Tokens

| Token | px | Usage |
|-------|-----|-------|
| `content_margin` | 28 | Outer padding of view content |
| `card_padding_h` | 24 | Horizontal card padding |
| `card_padding_v` | 20 | Vertical card padding |
| `section_spacing` | 20 | Space between major page-level components |
| `section_gap` | 16 | Space between sections |
| `field_gap` | 10 | Space between form fields |
| `inline_gap` | 6 | Space between inline elements like text/badges |
| `dialog_margin` | 24 | Outer dialog padding |
| `table_cell_h` | 16 | Table cell horizontal padding |
| `table_cell_v` | 12 | Table cell vertical padding |

### Rules

- Layouts query the active theme: ``current_theme().spacing.content_margin``
- Do not duplicate spacing constants.
- The architecture supports future density scaling.

---

## Component Sizing

| Token | px | Usage |
|-------|-----|-------|
| `icon_xs` | 12 | Tiny indicators |
| `icon_sm` | 14 | Inline status icons |
| `icon_md` | 16 | Standard icon (cards, headers) |
| `icon_ml` | 18 | Medium-large icons (buttons, drop zones) |
| `icon_lg` | 20 | Prominent icons |
| `icon_xl` | 24 | Hero icons, navigation |
| `icon_xxl` | 48 | Empty state graphics, giant icons |
| `button_height` | 36 | Standard button height |
| `input_height` | 36 | Text input height |
| `checkbox_size` | 18 | Checkbox indicator |
| `sidebar_width` | 240 | Navigation sidebar |
| `toolbar_height` | 48 | Top toolbar |
| `statusbar_height` | 32 | Bottom status bar |
| `table_row_height` | 44 | Table data row |
| `table_header_height` | 40 | Table header row |
| `progress_height` | 8 | Progress bar track |
| `scrollbar_width` | 10 | Scrollbar track |
| `empty_state_height` | 150 | Minimum height for empty table/list containers |

---

## Radius

| Token | px | Usage |
|-------|-----|-------|
| `xs` | 4 | Small badges, pills |
| `sm` | 8 | Buttons, inputs, checkboxes |
| `md` | 12 | Cards, menus, tiles |
| `lg` | 16 | Elevated panels, hero cards |
| `xl` | 20 | Modal dialogs |
| `pill` | 999 | Fully rounded chips/toggles |

---

## Elevation

Shadows are applied programmatically via ``apply_shadow()`` in ``effects.py``
(Qt QSS does not support ``box-shadow``).

| Level | Blur | Y-offset | Alpha | Usage |
|-------|------|----------|-------|-------|
| `none` | 0 | 0 | 0 | Flat surfaces |
| `sm` | 12 | 2 | 20 | Subtle hover lift |
| `md` | 16 | 4 | 30 | Cards, panels |
| `lg` | 32 | 8 | 40 | Popovers, raised elements |
| `overlay` | 48 | 12 | 50 | Modals, dialogs |

---

## Motion

Animation timing tokens for consistent, premium transitions.

| Token | ms | Usage |
|-------|----|-------|
| `fast` | 100 | Micro-interactions (hover, press) |
| `normal` | 160 | Standard fade/slide |
| `dialog` | 220 | Dialog open/close |
| `theme` | 250 | Theme switch cross-fade |
| `slow` | 400 | Page transitions |

### Rules

- All easing curves use ``OutCubic`` for a natural deceleration feel.
- View switches use the ``normal`` timing.
- Never use `linear` easing on UI transitions.

---

## Icons

- **Primary pack**: Lucide (1,756 SVGs, 24px grid, 1.75px stroke)
- **Fallback**: Embedded ``_ICON_BODIES`` dictionary (legacy icons)
- **Tinting**: Icons recolor via ``set_palette()`` on theme change
- **Roles**: Use ``make_icon("name", tone="primary")`` — never hardcode colors

See ``docs/UI_INFRASTRUCTURE.md`` for the icon cache architecture.

---

## Accessibility

- **Contrast**: All text meets WCAG AA (4.5:1 for body, 3:1 for large text)
- **Focus rings**: ``focus_ring`` color matches the accent; 2px solid border on
  keyboard focus
- **Text selection**: Enabled on all content labels
- **Minimum touch target**: 36px for buttons and inputs

---

## Premium Design Principles

1. **Native first** — Segoe UI, Windows conventions, familiar patterns.
2. **Neutral palette** — Cool grays, single restrained accent. No gratuitous
   color.
3. **Generous whitespace** — Ample margins and padding (4px-based scale).
4. **Subtle elevation** — Diffuse shadows, never harsh drop shadows.
5. **Consistent hierarchy** — Every label has a semantic role. No inline
   `setStyleSheet` for typography.
6. **Single source of truth** — All tokens in ``base.py``. Never duplicate.

---

## File Reference

| File | Role |
|------|------|
| `app/ui/themes/base.py` | All design tokens (spacing, typography, radius, sizing, elevation, animation) |
| `app/ui/themes/dark.py` | Dark color palette |
| `app/ui/themes/light.py` | Light color palette |
| `app/ui/themes/theme_manager.py` | Compiles tokens → QSS, global ``current_theme()`` accessor |
| `app/ui/effects.py` | Soft shadows, fade-in transitions |
| `app/ui/icons.py` | SVG icon system with theme-aware tinting |
| `app/ui/fonts.py` | Font registration (QFontDatabase) |
| `app/ui/assets.py` | Asset initialization coordinator |
