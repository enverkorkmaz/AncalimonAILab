# Antigravity Fleet — Brief Templates

Subagents start fresh with zero conversation history. Copy the matching template
and fill every placeholder verbatim before calling `invoke_subagent`.

---

## 1. Read-Only Research / Audit Lane

- `TypeName`: `"research"`
- `Workspace`: `"inherit"`
- `Role`: `"<Area> Researcher"` (e.g., `"API Schema Auditor"`)

```text
ROLE: Read-only technical investigator for <AREA>.

GOAL:
<One concrete question or audit deliverable.>

OWNS (READ-ONLY):
- <exact paths / directories to inspect>

DO-NOT-TOUCH:
- Do not edit or create any files.
- Do not touch D:\codex\AncalimonAILab\Brain (read-only reference only, skip visibility: private notes).

STEPS:
1. Inspect <path/symbol>. Verify <specific invariant>.
2. Check <edge cases / failure modes>.
3. Trace <caller -> callee or schema contract>.

OUT OF SCOPE:
- No web/network calls (this lane is offline).
- No refactoring proposals outside <AREA>.

REPORT FORMAT:
- Verified findings with exact file paths and line numbers.
- Uncertainties / gaps (mark clearly if not verifiable locally).
- Concrete risks ranked High / Medium / Low.
```

---

## 2. Isolated Write Lane (Preferred — Shape A)

- `TypeName`: `"self"`
- `Workspace`: `"branch"` (or `"share"`)
- `Role`: `"<Module> Implementer"` (e.g., `"Pivot Engine Builder"`)

```text
ROLE: Implementation lane for <MODULE>.

BASELINE:
Commit <BASE_SHA>. Shared interfaces/schemas are fixed in <INTERFACE_FILE>.

GOAL:
<Exact behavior to implement.>

OWNS (you may create/edit ONLY these paths):
- <path/to/module_a>
- <path/to/test_module_a>

DO-NOT-TOUCH:
- <sibling_file_1> (owned by <Sibling Lane>)
- <shared_entry_or_config> (owned by orchestrator)
- D:\codex\AncalimonAILab\Brain (never write to the vault)

STEPS:
1. Implement <function/class> matching <exact signature & edge cases>.
   Acceptance: <specific check>.
2. Write unit tests covering <happy path, boundary, invalid input, no-lookahead>.
   Acceptance: `<exact test command>` exits 0.
3. Review `git status` and `git diff` to ensure only OWNED files changed.
4. Create ONE commit with message: `feat(<scope>): <summary>`.

OUT OF SCOPE:
- Do not modify shared entry points, lockfiles, or unrelated files.
- Do not push to remote or run repo-wide unrelated scripts.
- Windows PowerShell 5.1: do not use `&&` or `||`.

REPORT FORMAT:
- Status: DONE | BLOCKED | FAILED
- Commit SHA (if DONE)
- Changed files list
- Exact verification command and pass/fail summary
- Open risks or deviations from spec (never hide failures)
```

---

## 3. Shared-Tree Write Lane (Shape B — Strictly Disjoint Files)

- `TypeName`: `"self"`
- `Workspace`: `"inherit"`
- `Role`: `"<Module> Builder"`

Same structure as Template 2, **except replace Steps 3–4 with:**
```text
3. Do NOT run git commit, git checkout, git reset, or repo-root full builds.
4. Run ONLY the targeted test for your owned module: `<targeted command>`.
5. If sibling edits appear in files outside OWNS, leave them untouched and note
   them in your report.
```

---

## 4. Second-Opinion / Gate Review Lane

- `TypeName`: `"research"` (or `"self"` if running verification commands is required)
- `Workspace`: `"inherit"`
- `Role`: `"<Area> Gate Reviewer"`

```text
ROLE: Independent skeptical reviewer (second opinion). Assume claims may be wrong.

GOAL:
Verify the implementation in <PATHS / DIFF> against <SPEC / INVARIANTS>.

CHECK SPECIFICALLY:
1. Correctness bugs, off-by-one errors, look-ahead/repaint leaks, or race conditions.
2. Schema mismatches against real external contracts (strings vs floats, timezone/UTC, pagination, null/empty).
3. Missing failure handling (HTTP 429, malformed payload, partial writes).
4. Untested paths or mocks hiding real behavior.

OUT OF SCOPE:
- Do not rewrite code or nitpick style preferences.

REPORT FORMAT:
- Verdict: PASS | PASS_WITH_RISKS | FAIL
- Findings ordered by severity (blocker / major / minor) with file:line evidence.
- Missing tests required before merge.
```

---

## 5. Image Asset Lane

- `TypeName`: `"image-generator"`
- `Role`: `"<Asset> Designer"`
- One distinct asset per call (parallelize multiple independent assets).

```text
USE CASE: <icon | banner | ui-mockup | diagram | illustration>
SUBJECT: <centered subject and key details>
COMPOSITION: <framing, aspect ratio, negative space for text/UI>
STYLE: <specific visual anchor / medium>
PALETTE: <hex colors if exact matching matters>
BACKGROUND: <solid color / scene / clean neutral>
CONSTRAINTS: no watermark, no unintended text, no extra logos.
OUTPUT: save PNG to <TARGET_PATH> and report the saved absolute path.
```
