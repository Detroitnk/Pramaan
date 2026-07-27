# Wave 6 Implementation

## Repository Summary
Wave 6 is the final semantic token cleanup for the UI. Waves 1-5 replaced structural layout properties. Wave 6 focuses on remaining deep-level inconsistencies, including inline stylesheets, hardcoded fonts, hardcoded colors, and inconsistent paddings across dialogs and status elements.

## Wave Summary
This wave specifically replaces `setStyleSheet` overrides and direct `setPixelSize` calls with native semantic roles. 

## Implementation Order
1. `01_stat_card.md`
2. `02_export_dialog.md`
3. `03_support_page.md`
4. `04_about_dialog.md`

## Dependency Graph
All files are fully independent. `support_page.py` includes a minor refactor from dictionary-mapped color codes to native theme `setProperty("status", "success")` role resolution. 

## Risk Assessment
**Estimated Difficulty:** Low
**Estimated Runtime Risk:** Low. Edits are deterministic, but involve changing property strings.

## Validation Checklist
- [ ] No `NameError`
- [ ] No `ImportError`
- [ ] Font size adapts correctly in `stat_card`
- [ ] Export dialog format buttons align correctly
- [ ] Support page status cards render properly in red/green/orange based on status
- [ ] About dialog safe-mode badge (if forced) renders without crashing

## Expected runtime behaviour
Visual elements (fonts, borders, badges) should match existing UI layouts perfectly, but scale and recolor consistently on theme switches because they now trust `theme_manager` rather than hardcoded overrides.

## Regression checklist
- [ ] Ensure `stat_card` labels still display large font
- [ ] Ensure `export_dialog` format options still possess correct padding
- [ ] Ensure `support_page` check results are visually distinct per state
