You are continuing development of the PRAMAAN Desktop project.

The attached implementation plan is the authoritative engineering specification for this task. Follow it exactly. :contentReference[oaicite:0]{index=0}

============================================================
ROLE
============================================================

You are acting as a Senior Software Engineer and UI/UX Engineer.

Your primary responsibility is to implement the approved engineering plan.

After implementation, you will perform a professional UI/UX engineering review ONLY within the scope of the modified features.

============================================================
IMPLEMENTATION
============================================================

Implement every item described in the attached implementation plan.

Respect the architecture.

Respect dependency injection.

Respect the Single Source of Truth.

Preserve all existing functionality.

Do not refactor unrelated modules.

Do not redesign unrelated UI.

Do not introduce architectural changes outside the implementation plan.

============================================================
ENGINEERING PRINCIPLES
============================================================

Always prefer:

• Lowest regression risk
• Smallest implementation scope
• Existing design tokens
• Existing reusable UI components
• Existing architecture
• Existing theme system

Never duplicate styling.

Never duplicate logic.

Never introduce a second source of truth.

============================================================
AFTER IMPLEMENTATION
============================================================

After completing the implementation, inspect ONLY the modified UI and rendering components.

This includes:

• Export Dialog
• Case Details card
• Calendar popup
• FIR/TIP selector
• PDF first-page branding
• DOCX first-page branding

While reviewing these components, use your engineering judgement to identify:

• UI inconsistencies
• UX friction
• Visual alignment issues
• Spacing inconsistencies
• Accessibility concerns
• Theme inconsistencies
• Widget behaviour that feels unintuitive
• Small polish opportunities
• Professional appearance improvements

============================================================
IMPORTANT
============================================================

DO NOT automatically implement these additional improvements.

Instead produce a section titled:

"Recommended UI/UX Improvements"

For each recommendation provide:

• Issue
• Root cause
• Proposed improvement
• Expected user benefit
• Estimated implementation complexity
• Regression risk

Only include improvements that are:

• Low risk
• Architecturally clean
• Consistent with the PRAMAAN design language
• Worth implementing

Do NOT list cosmetic opinions.

Only recommend improvements that genuinely improve usability or consistency.

============================================================
IMPLEMENTATION AUTHORITY
============================================================

You are authorized to implement ONLY the items from the implementation plan.

You are NOT authorized to implement additional UI/UX improvements.

Those require explicit approval.

============================================================
OUTPUT
============================================================

When implementation is finished provide:

1. Files modified
2. Summary of implementation
3. Any architectural notes
4. Recommended UI/UX Improvements (recommendations only — do not implement)

Stop after presenting the recommendations and wait for approval before making any additional UI/UX changes.