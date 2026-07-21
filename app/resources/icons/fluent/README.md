# Microsoft Fluent UI System Icons

## Source
- **Repository**: [microsoft/fluentui-system-icons](https://github.com/microsoft/fluentui-system-icons)
- **Format**: SVG (Regular weight, 24px grid)

## License
- **License**: MIT License
- **Copyright**: Microsoft Corporation

## Version
- **Snapshot Date**: July 2026

## Update Procedure
To update or add new icons from the Fluent UI System Icons repository:
1. Navigate to the `assets/` folder in the official [GitHub repository](https://github.com/microsoft/fluentui-system-icons/tree/master/assets).
2. Locate the desired icon (e.g., `Search/SVG/ic_fluent_search_24_regular.svg`).
3. Download the raw SVG file into this directory (`app/resources/icons/fluent/`).
4. Keep the original filename format or rename consistently.
5. Update `app/ui/fluent_icons.py` to add mapping for the new icon if necessary.

## Usage
These icons are loaded exclusively by `fluent_icons.py` for scoped usage (e.g. within `CompletionDialog`) to avoid global regression in the primary `icons.py` loader.
