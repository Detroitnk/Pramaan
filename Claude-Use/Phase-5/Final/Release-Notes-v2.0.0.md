# PRAMAAN v2.0.0 Release Notes

## Summary
PRAMAAN v2.0.0 is a major milestone release focusing on enterprise-grade performance, rigorous code quality, and a highly polished, accessible user experience. The application can now smoothly handle scanning hundreds of thousands of files without compromising UI responsiveness.

## New Features
- **Semantic UX System**: Full migration to a design token system ensuring consistent spacing, sizing, and colors across all themes.
- **Enhanced Progress Tracking**: New smoothed ETA calculations and optimized UI updates provide a fluid, real-time look into active scan and verification tasks.

## Performance Improvements
- **Event Throttling**: Progress messages are now dynamically throttled, preventing the application UI from locking up during extremely fast I/O operations.
- **Formatter Fastpaths**: Data formatting pipelines have been optimized for faster rendering of large data tables.

## Accessibility
- **Keyboard Navigation**: Complete overhaul of Tab navigation and focus indicators.
- **Screen Reader Enhancements**: Dialogs and complex UI elements now provide better contextual hints and accessible names.
- **Contrast**: Global theme tokens updated for maximum readability in both Light and Dark modes.

## Code Quality
- **Zero Static Warnings**: Comprehensive code cleanup resolving all shadowed imports, unused variables, and typing discrepancies.
- **Hardened Architecture**: Stronger separation of concerns between background worker threads and the main UI event loop.

## Bug Fixes
- Fixed an issue where the UI could become unresponsive during high-speed SSD verification.
- Corrected dialog geometry hardcoding that caused clipping on high-DPI displays.

## Developer Improvements
- Established a permanent, deterministic manifest workflow for automated engineering.
- Added strict uniquely anchored replacement rules to prevent code drift.

## Known Issues
- Very rapid switching between Light and Dark themes may cause a slight delay in icon repainting. This does not affect application stability.
