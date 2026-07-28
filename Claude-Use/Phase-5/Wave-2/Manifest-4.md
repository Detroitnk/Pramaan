# Manifest 4: Verify View (Unused Locals)

## ALREADY IMPLEMENTED RULE
If a requested behavior already exists, replace that edit with "Already implemented". Do not modify code.

## Overview
Resolve verified dead code (unused F841 local variables) from `verify_view.py`.

## Target Files
1. `app/ui/views/verify_view.py`

## 1. `app/ui/views/verify_view.py`

### [PRECHECK]
1. Locate the `_inspect_manifest` method inside the `VerifyView` class.
2. Find the specific `try` block that handles PDF/DOCX extraction (under `if suffix in (".pdf", ".docx"):`).
3. Within that block, locate the exact `except ManifestExtractionError as exc:` clause.
4. Search only within that specific `except` block. Verify `exc` appears exactly once (the declaration itself). If `exc` is referenced anywhere else inside this block, **STOP**.
5. Locate the subsequent `except Exception as exc:` clause in the same `try` block.
6. Search only within that specific `except` block. Verify `exc` appears exactly once (the declaration itself). If `exc` is referenced anywhere else inside this block, **STOP**.

**CRITICAL RULE:** If the `_inspect_manifest` method does not exist, or either exception block cannot be located exactly once, **STOP** immediately.
- Do not search elsewhere in the repository.
- Do not substitute another exception block.
- Do not guess.

### [IMPLEMENTATION]
- **Edit 1:** Inside the `_inspect_manifest` method's try/except block, change `except ManifestExtractionError as exc:` to just `except ManifestExtractionError:`.
- **Edit 2:** Inside the `_inspect_manifest` method's try/except block, change `except Exception as exc:` to just `except Exception:`.

## [PRECHECK FINAL]
Verify:
- file compiles
- no other logic changes were made
If not, **STOP**.

## [VALIDATION]
- Flake8 run against this file returns 0 errors for F841.

## Forbidden Changes
- Do not refactor UI layout code.
- Do not modify exception handling logic beyond removing the unused `as exc` binding.

## Edit Budget
- Maximum edits: 2
If a third edit becomes necessary, STOP.

## Diff Budget
- MAX FILES: 1
- MAX INSERTIONS: 2
- MAX DELETIONS: 2

## Regression Rule
- If any tests fail post-edit, revert all changes in this manifest.

## Confidence Rule
- If PRECHECK fails or variables are in use, abort and notify Architect.

## Output Format
- Exact file matches only. 

## STOP
- Proceed to validation only on success.
