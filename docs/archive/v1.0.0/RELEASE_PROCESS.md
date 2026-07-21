# Release Process

**Version:** 1.0  
**Project:** Pramaan (FolderHash Desktop)

To manage risk and stabilize code, all releases must flow through the following defined maturity levels.

## 1. Release Levels

### 1.1 Prototype
- **Definition:** Rapid feature exploration. 
- **Rule:** Code in prototype branches must NEVER be merged directly to mainline. It must be rewritten following the Constitution once the architecture is proven.

### 1.2 Development
- **Definition:** Feature implementation underway. Architecture sound, but unstable.
- **Rule:** Permitted in active Phase branches. 

### 1.3 Alpha
- **Definition:** Feature complete.
- **Rule:** Subject to internal Engineering Review Board (ERB) testing only. No external distribution.

### 1.4 Beta
- **Definition:** Pre-release.
- **Rule:** All known critical bugs resolved. External user testing permitted.

### 1.5 Release Candidate (RC)
- **Definition:** Code Freeze.
- **Rule:** Mandatory Security Review Gate must be passed. ONLY P0 critical hotfixes or security patches are permitted to be merged.

### 1.6 Stable
- **Definition:** Production ready.
- **Rule:** Zero known regressions. Distributed to end users.

### 1.7 Long Term Support (LTS)
- **Definition:** Frozen feature set on an older major version.
- **Rule:** Receives only security and P0 critical hotfixes.

## 2. Release Approval Gates
A release cannot move to RC or Stable without explicit ERB and CEO sign-off, confirming all `TESTING_STANDARD.md` metrics have been met, specifically Performance Budgets and Zero Regressions.

## 3. Rollback Policy
If a Stable release causes data loss or a Critical startup regression, a Rollback (`git revert` or tag demotion) is mandatory. The application must not remain in a broken state while engineers debug the issue.

## 4. Hotfix Workflow
1. **Stop:** Cease all normal pipeline work.
2. **Root Cause Analysis (RCA):** Identify exactly why the failure bypassed testing.
3. **Minimal Change Policy:** Implement the absolute smallest differential required.
4. **Post-Fix Verification:** Prove regression is eliminated.
5. **Lessons Learned:** Log failure details in `DECISIONS.md` or a Post-Mortem file.
