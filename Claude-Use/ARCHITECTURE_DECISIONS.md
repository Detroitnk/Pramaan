# PRAMAAN Architectural Decisions

**AD-001**
Theme tokens (`ThemeManager`, `Sizing`, `Spacing`, etc.) are the Single Source of Truth (SSOT). Do not use inline CSS.

**AD-002**
Claude never performs repository analysis. Claude only implements exact diffs from manifests.

**AD-003**
Gemini strictly owns all QA and validation (Compile, Runtime, Packaging, Auditing).

**AD-004**
No opportunistic refactoring. Stick exactly to the boundaries of the edit budget.

**AD-005**
No new design tokens can be created or inferred without explicit approval.

**AD-006**
PRAMAAN supports Live Theme Switching. However, any structural updates required to support it in Python (like observers) must be proven as defects before modifying infrastructure.

**AD-007**
UNIQUE REPLACEMENT RULE: AI manifests must use uniquely anchored replacement blocks. Every Replace block must resolve to exactly one location. Do not infer or choose between multiple matches.
