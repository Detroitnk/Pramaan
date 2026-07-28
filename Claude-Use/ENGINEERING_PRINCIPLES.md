# PRAMAAN ENGINEERING PRINCIPLES

1.
Business Logic First
Never modify application behaviour unless explicitly instructed.

2.
Mechanical Means Mechanical
If a manifest specifies replacements,
perform only those replacements.

3.
No Architecture Decisions
Never introduce observers,
signals,
event buses,
helpers,
or abstractions.

4.
Repository Is Source Of Truth
Never infer APIs.
Never invent functions.

5.
Patch First
Validate Later.
Claude never performs validation.

6.
PRECHECK Required
Every manifest begins with PRECHECK.

7.
Abort On Drift
If FIND block differs,
STOP.

8.
No Opportunistic Refactoring

9.
No Token Creation
Use existing design system.

10.
Preserve Public APIs

11.
Proven Styling Only
Before proposing any UI styling change,
Gemini must first prove one of the following:

1.
The exact styling pattern already exists elsewhere
in the repository.

OR

2.
The change is explicitly documented
in the project's design system.

If neither condition is satisfied,
the change is not eligible for a mechanical manifest.
