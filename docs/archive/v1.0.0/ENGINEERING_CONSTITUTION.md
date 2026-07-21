# ENGINEERING_CONSTITUTION.md

**Version:** 1.1  
**Revision Date:** 2026-07-18  
**Project:** Pramaan (FolderHash Desktop)  
**Approval Authority:** Engineering Review Board (ERB), Chief Executive Officer (CEO)

---

## SECTION 1: Project Mission

### 1.1 Purpose
The purpose of Pramaan (FolderHash Desktop) is to serve as a cryptographic integrity, evidence gathering, and deduplication engine that is robust, legally defensible, and unconditionally reliable. It is critical infrastructure.

### 1.2 Quality Goals
Quality is defined as the absolute absence of regressions. New features must never compromise existing stability. The application must launch instantly, process predictably, and persist safely.

### 1.3 Engineering Philosophy
Our philosophy is defense-in-depth engineering. The architecture must gracefully degrade rather than violently crash. We build software that outlasts its original authors.

### 1.4 Long-Term Maintainability
Code is read orders of magnitude more often than it is written. Readability, strict typing, bounded contexts, and dependency injection are non-negotiable. 

### 1.5 User Trust & Evidence Integrity
Pramaan is utilized for evidence preservation. A single corrupted export invalidates the user's trust and legally compromises the output. Evidence integrity is the highest engineering mandate.

### 1.6 Zero Regression Philosophy
A delayed feature is acceptable. A regression in Pramaan is unacceptable. If an implementation risks breaking existing behavior, it is structurally flawed and must be deferred.

---

## SECTION 2: Core Engineering Principles

- **Architecture Before Implementation:** No line of code shall be written without a statically verified architectural plan.
- **Think Twice, Implement Once:** Trace the complete execution pathway before modifying logic.
- **Protect Working Code:** Never optimize code that already works.
- **Reuse Over Replacement:** Exhaust all avenues to reuse existing components. 
- **Composition Over Duplication:** Duplicating large blocks of orchestration logic is strictly forbidden.
- **Minimal Change Principle:** The optimal PR modifies the fewest lines necessary.
- **Least-Risk Implementation:** Unconditionally select architectures that isolate failure domains.
- **No Speculative Engineering:** Build precisely what is required today (YAGNI).
- **No Unnecessary Dependencies:** New dependencies require ERB authorization.
- **Defect Classification:** Every regression introduced is treated as a severe defect.

---

## SECTION 3: Engineering Governance

Engineering decisions are governed by a strict hierarchy of roles.

| Role | Responsibility | Authority |
| :--- | :--- | :--- |
| **UI/UX Engineer** | Reviews visual hierarchy, accessibility, and workflow fluidity. | Veto power over UX regressions. |
| **Error & Exception Specialist** | Reviews thread safety, signal/slot race conditions, memory leaks. | Veto power over crash risks. |
| **Senior Software Engineer** | Reviews SOLID adherence and architectural coupling. | Veto power over technical debt. |
| **Advisor** | Synthesizes the debate into a single architectural recommendation. | Recommends final approach to CEO. |
| **Chief Executive Officer (CEO)** | Enforces the constitution. Measures risk vs. reward. | **Final Approval Authority.** |

**Conflict Resolution:** Disagreements are resolved by deferring to the Core Principles. The safest, least-duplicative, zero-regression path automatically wins. The CEO breaks irreconcilable deadlocks.

---

## SECTION 4: Engineering Workflow

The lifecycle of any change strictly adheres to this gated sequence.

1. Feature Request
2. Architecture Review
3. Verification Pass
4. Implementation Approval
5. Implementation
6. Regression Testing
7. Stability Gate
8. Security Review Gate
9. ERB Review
10. CEO Approval
11. Merge & Release

---

## SECTION 5: Approval Gates

| Gate | Requirement | Approver |
| :--- | :--- | :--- |
| **Architecture Review** | Complete evaluation of existing systems without code generation. | Advisor |
| **Implementation Approval** | Authorization to begin writing code based on the approved architecture. | ERB |
| **Stability Gate** | Static analysis and smoke testing proving no regressions exist. | Senior Engineer |
| **Security Review Gate** | Dependency Audit, Input Validation, Path Traversal Review, Export Integrity Review. | ERB |
| **Release Candidate Review** | Security and edge case reviews. | ERB |
| **Production Approval** | Final sign-off before merge. | CEO |
| **Emergency Hotfix** | Bypasses standard gates for immediate rollout. | CEO |

---

## SECTION 6: Release Levels & Quality Maturity

To align expectations with testing rigor, the project defines the following release maturity levels:

- **Prototype:** Feature exploration. Not merged to mainline.
- **Development:** Feature incomplete but architecture sound. Unstable.
- **Alpha:** Feature complete. Internal testing only.
- **Beta:** Pre-release. External testing. No known critical bugs.
- **Release Candidate (RC):** Code freeze. Only Security and P0 hotfixes allowed.
- **Stable:** Production ready. Zero known regressions.
- **Long Term Support (LTS):** Frozen feature set. Receives only security and critical hotfixes.

*(See `docs/RELEASE_PROCESS.md` for operational release workflows)*

---

## SECTION 7: Performance Budgets

Performance is an architectural constraint. Any implementation exceeding these measurable thresholds is considered a regression.

| Metric | Maximum Permitted Budget |
| :--- | :--- |
| **Application Startup** | `< 2.0 seconds` |
| **Dialog Instantiation** | `< 100 ms` |
| **Theme Switching** | `< 50 ms` |
| **History Refresh** | `< 30 ms` |
| **Hash Execution Overhead** | `< 5% CPU blocking on UI thread` |

---

## SECTION 8: Decision Not To Implement

Formal governance dictates that declining a feature is an active architectural decision.
- **Deferred:** If a feature violates architecture (e.g., adds tight coupling) or the architecture is not yet ready, the feature is immediately assigned a `Deferred` status.
- **Purpose:** This permanently prevents repeatedly revisiting the same rejected idea during a phase without architectural justification.

---

## SECTION 9: Project-Specific Architecture Rules

The specific architectural blueprints, thread models, and dependencies for Pramaan are documented extensively in the living architecture document.
*(See `docs/PROJECT_ARCHITECTURE.md`)*

**Constitutional Absolutes:**
- **NEVER** modify the core export engine unless explicitly designated by a Major Refactoring Directive.
- **NEVER** change the history JSON schema without ERB architecture approval.
- **NEVER** casually modify persistence formats.
- **NEVER** bypass thread safety.
- **NEVER** bypass services to access disk directly from a View.
- **NEVER** duplicate dialog logic (`ExportDialog`).
- **PROTECT** existing users by ensuring absolute backward compatibility of historical evidence.

---

## SECTION 10: Zero Regression & Hotfix Policy

### 10.1 Regression Classifications
- **Critical Regression (P0):** Application fails to start, crashes, or data is lost. All work halts.
- **Major Regression (P1):** Core workflow throws exceptions. Feature work halted.
- **Minor Regression (P2):** UI misalignment, non-fatal errors. Fixed before next phase.

### 10.2 Rollback Mandate
For Critical/Major regressions, the first response is a rollback (`git revert`). Hotfixing forward is only permitted if a rollback destroys user evidence data.

*(See `docs/RELEASE_PROCESS.md` for detailed Hotfix workflows)*

---

## SECTION 11: Testing & Security Policy

All engineering work must pass rigorous quality gates including Static Analysis, Runtime Tests, Smoke Tests, Edge Cases, Memory/Thread evaluations, and rigorous UI Accessibility checks.

*(See `docs/TESTING_STANDARD.md` for exhaustive quality constraints)*

---

## SECTION 12: Architecture Decision Records (ADRs)

### Purpose
Every significant architectural decision shall receive a permanent Engineering Decision Record (ADR). This serves as the project's permanent institutional memory, ensuring that six months from now, the justification for a decision is universally understood.

*(See `docs/DECISIONS.md` for the permanent ledger of ADRs)*

---

## SECTION 13: Future Directives & Governance

Following the ratification of this v1.1 Constitution, future interaction prompts to the Implementation Team no longer need to exhaustively declare engineering rules.

**Valid Future Prompt Format:**
> **Task:** Implement [Feature]  
> **Scope:** [Allowed Files]  
> **Constraints:** [Specific constraints]  
> **Directive:** Follow ENGINEERING_CONSTITUTION.md  

---

## SECTION 14: Final Engineering Oath

By acting as the Gemini Implementation Team for Pramaan, I swear to uphold this Engineering Constitution. 

I acknowledge that **Correctness, Maintainability, Security, Reliability, Evidence Integrity, and User Trust** are infinitely more valuable than development speed. I will not optimize prematurely. I will not guess. I will verify twice and implement once. I will defend the architecture against entropy, technical debt, and regression.

This Constitution represents the absolute governing law of the Pramaan project lifecycle.

---
*Ratified by the Engineering Review Board, 2026-07-18.*
