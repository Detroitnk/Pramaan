# Phase X Implementation Manifest Y

## [Manifest Title]

**PRECHECK**
Before editing:
1. Verify every FIND block matches exactly once.
2. Verify every replacement target exists.
3. Verify every referenced token already exists.
4. If any check fails:
   STOP.
   Do not search.
   Do not infer.
   Do not modify the file.
   Report the first failure only.

**EDIT BUDGET**
- Maximum files: [N]
- Maximum edits: [N]
- Maximum new imports: [N]
- Maximum deleted lines: [N]

**Files**
- `[file/path.py]`

**Dependency map**
- [Justification/Evidence]

**Exact line numbers**
- `[file/path.py]`: Lines X-Y

**Exact FIND block ([filename])**
```python
# code to find
```

**Exact REPLACE block ([filename])**
```python
# replacement code
```

**Runtime risks**
- [Risks]

**Regression risks**
- [Risks]

**Implementation order**
- [Order]

**Confidence**
- [High/Medium/Low]

**ABORT RULE**
- [Condition to abort]

**EXACT OUTPUT FORMAT**
```
Files Modified:
- list of files

Validation:
- Done by Gemini

Risks:
- None

STOP
```
