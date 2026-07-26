# Phase 1: Time Utilities Implementation
**CASE A - Architecture Safe** (Frozen Interfaces Not touched)

## Objective
Centralize all datetime operations into a single utility file to eradicate scattered inline generation and standardise formatting.

## Precondition
**Verify no existing centralized date/time utility exists.** If one already exists in `app/utils`, STOP and report instead of creating a duplicate. Extend the existing one.

## Expected Diff
- **Files**: 2 (`app/utils/time_utils.py`, `tests/unit/test_time_utils.py`)
- **LOC**: ~50
- **Tests**: 6
- **Risk**: Low
- **Dependencies**: None

## Implementation

### File
`app/utils/time_utils.py` [NEW]

### Functions to Implement

#### 1. `now_utc() -> str`
- **Signature**: `def now_utc() -> str:`
- **Return Type**: `str`
- **Behaviour**: Returns the current UTC time as an ISO 8601 string.
- **Example**: `"2026-07-20T14:30:00+00:00"`

#### 2. `parse_iso(iso_str: str) -> datetime`
- **Signature**: `def parse_iso(iso_str: str) -> datetime:`
- **Return Type**: `datetime.datetime`
- **Behaviour**: Parses an ISO 8601 string. Must safely handle the `"Z"` suffix (replace with `"+00:00"`) for Python < 3.11 compatibility.
- **Example**: `parse_iso("2026-07-20T14:30:00Z")` returns a timezone-aware UTC datetime.

#### 3. `format_display_datetime(iso_str: str) -> str`
- **Signature**: `def format_display_datetime(iso_str: str) -> str:`
- **Return Type**: `str`
- **Behaviour**: Parses the given ISO string and formats it for UI display. **MUST** follow the Display Policy selected in `00_STATUS.md`. Do not hardcode to UTC if Local Time was selected. Must append explicit timezone labels.

#### 4. `format_display_date(iso_str: str) -> str`
- **Signature**: `def format_display_date(iso_str: str) -> str:`
- **Return Type**: `str`
- **Behaviour**: Returns just the date portion according to the Display Policy.

#### 5. `format_display_time(iso_str: str) -> str`
- **Signature**: `def format_display_time(iso_str: str) -> str:`
- **Return Type**: `str`
- **Behaviour**: Returns just the time portion according to the Display Policy (e.g., `02:30 PM UTC`).

#### 6. `format_filename(iso_str: str) -> str`
- **Signature**: `def format_filename(iso_str: str) -> str:`
- **Return Type**: `str`
- **Behaviour**: Parses the given ISO string and formats it for safe inclusion in filenames.
- **Example**: `"2026-07-20_143000"`

## Tests
Implement exact unit tests in `tests/unit/test_time_utils.py`:
- [x] `now_utc()` returns UTC ISO8601 string.
- [x] `parse_iso(Z)` successfully parses "Z" suffixed strings.
- [x] `parse_iso(+00:00)` successfully parses offset strings.
- [x] `format_display_datetime()` accurately formats and applies label.
- [x] `format_display_date()` accurately formats date.
- [x] `format_display_time()` accurately formats time.
- [x] `format_filename()` accurately outputs filesystem-safe string.

## Verification
- Unit tests pass.
- No existing utility was duplicated.

## Rollback
- Delete `app/utils/time_utils.py` and `test_time_utils.py`.

## Definition of Done
- `time_utils.py` contains all 6 utility functions.
- All 7 specified tests are implemented and passing.
