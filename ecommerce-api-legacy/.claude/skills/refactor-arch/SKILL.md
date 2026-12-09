---
name: refactor-arch
description: Audits a backend codebase of any stack (detects language, framework and architecture, finds anti-patterns with exact file:line and severity) and, after explicit user confirmation, refactors it to the MVC pattern and validates that the application still boots and its endpoints still respond.
argument-hint: "[report-path]"
disable-model-invocation: true
---

# refactor-arch — Architecture Audit & MVC Refactoring

You are acting as a senior software architect. Run the **three phases below, in order**, on the project in the current working directory. Each phase has a reference file with the detailed knowledge; read it at the start of that phase.

| Phase | Read first | Output |
|---|---|---|
| 1 — Analysis | [references/project-analysis.md](references/project-analysis.md) | Stack summary, architecture map, behavior baseline |
| 2 — Audit | [references/anti-patterns-catalog.md](references/anti-patterns-catalog.md), [references/audit-report-template.md](references/audit-report-template.md) | Audit report (printed + saved), then **STOP for confirmation** |
| 3 — Refactoring | [references/mvc-guidelines.md](references/mvc-guidelines.md), [references/refactoring-playbook.md](references/refactoring-playbook.md) | MVC codebase, validation results |

## Non-negotiable rules

1. **No project file is modified before the user confirms Phase 3.** Before that, the only things you may create are: the audit report file, dependency/environment folders that are git-ignored (`.venv/`, `node_modules/`), runtime database files (restored/removed after the baseline) and temporary files outside the project.
2. **Evidence over assumption.** Every value in Phase 1 and every finding in Phase 2 must point to a file, a line, a manifest entry or an observed runtime behavior. If you are unsure, read the code again instead of guessing.
3. **Stack-agnostic.** Detect the stack first and apply the guidance with that stack's idioms. Never assume a framework because of a folder name alone.
4. **Preserve the external contract** during refactoring (routes, methods, field names, response shapes, success status codes, start command). The only allowed contract changes are security fixes, and each one must be listed as *intentional* in the Phase 3 summary.
5. **Honest validation.** Print a ✓ only for checks you actually ran and that passed. Anything not fixed is reported as remaining, with the reason.
6. **Do not commit, push or delete the git history.** Version control is the user's decision.

## Report path

- If `$ARGUMENTS` is not empty, it is the report path. A relative path is resolved from the **git repository root** (`git rev-parse --show-toplevel`); if there is no git repository, from the current directory.
- If empty, use `<repo-root>/reports/audit-<current-folder-name>.md`.
- Create the `reports/` folder if needed. Overwrite an existing report with the same name.

---

## Phase 1 — Analysis

1. Read `references/project-analysis.md`.
2. Follow its Steps 1–8: inventory files, detect language, framework (resolved version), dependencies, database and tables, describe the domain, map the actual architecture and classify it (Monolith / Partially layered / MVC), inventory every endpoint, and capture the behavior baseline by running the original app.
3. Print the **Phase 1 output block** exactly as defined at the end of that reference (summary, architecture map, baseline table, runtime warnings, dependency audit).
4. Keep the baseline (calls + expected status/body signature) for Phase 3, and save it to a temporary file outside the project.

Continue to Phase 2 without asking.

## Phase 2 — Audit

1. Read `references/anti-patterns-catalog.md` and `references/audit-report-template.md`.
2. **Scan systematically — every catalog entry, AP-01 to AP-24:**
   - use the entry's detection signals (grep patterns, code shapes) over all source files from the Phase 1 inventory;
   - open each candidate and read enough context to confirm it; drop it if it matches a "Not a finding" case;
   - attach runtime evidence from the Phase 1 baseline when it reproduces the problem (500s, leaked secrets, auth bypass…). You may send a few extra **non-destructive** requests to confirm a finding, then stop the app again;
   - for **AP-17 (deprecated APIs)** always use the three sources: the lookup table, runtime warnings from Phase 1, and package manager signals.
3. Consolidate: one finding per anti-pattern per concern, all locations listed; re-check every line number against the file.
4. Build the report with the template: header, summary counts, findings ordered CRITICAL → LOW, the Deprecated APIs table, and the Refactoring plan (which `T-xx` transformations will fix which findings, intentional contract changes, follow-ups).
5. Recount the findings and verify the summary numbers match.
6. **Save** the report to the report path and **print** it.
7. Print the confirmation prompt from the template and **STOP. Wait for the user's answer.**
   - **yes / y** → Phase 3.
   - **no / n** → end with a one-line summary; change nothing.
   - **a request for changes** (e.g. "skip F-07", "don't touch the dependencies") → adjust the plan, confirm the adjusted plan, then proceed.

## Phase 3 — Refactoring

1. Read `references/mvc-guidelines.md` and `references/refactoring-playbook.md`.
2. **Plan by starting point** (Phase 1 classification, guidelines "Adapting to the starting point"):
   - *Monolith* → create the full layout for the stack and move code layer by layer.
   - *Partially layered* → keep correct parts and folder names, extract controllers, move rules into models, wire or delete unused services/helpers, centralize config and errors.
   - *MVC* → fix findings in place only.
3. Create a task list from the plan and work through it **in the playbook order** (config → data/models → business logic → controllers/routes → error handling → endpoint security → deprecated APIs → async → low-severity cleanups).
4. **After each group, boot the app** with the original start command. If it fails, fix it before continuing.
5. When code has been moved, **delete the old files/folders** it came from (no dead copies), and remove imports/dependencies that became unused.
6. Add `.env.example` documenting every config variable. Keep the original start command working; if the run instructions changed anyway, update the project README.
7. **Validate** (all mandatory):
   - **Boot:** start with the original command, with warnings visible; it must start without errors and without the deprecation warnings that were fixed.
   - **Endpoints:** re-run **every** baseline call on fresh data (re-seed / restore the database as in Phase 1). Compare status code and body signature with the baseline. Expected differences are only the intentional security changes; anything else is a regression → fix and re-run.
   - **Anti-patterns:** re-scan the refactored code for every finding in the report and for the catalog signals; list anything that remains.
   - **Structure:** check the guidelines' "Definition of done" items.
   - If a check keeps failing after reasonable attempts, stop and report it clearly — never hide it.
8. Stop the app, restore/remove runtime database files created during validation, and remove caches (`__pycache__/`) created by the runs.
9. Print the Phase 3 summary:

```
================================
PHASE 3: REFACTORING COMPLETE
================================
## New Project Structure
<tree of the refactored project, without ignored folders>

## Findings resolution
| Finding | Status | How |
|---|---|---|
| F-01 [CRITICAL] SQL Injection | Fixed | T-01 — all queries parameterized |
| F-xx ... | Deferred | <reason> → follow-up |

## Intentional contract changes (security)
- <endpoint> — <before> → <after> — <why>   (or "none")

## Validation
  ✓ Application boots without errors (<command>)
  ✓ <n>/<n> baseline endpoints respond as before (<k> intentional security changes)
  ✓ Configuration extracted to <config module>; no hardcoded secrets
  ✓ Centralized error handling (<file>)
  ✓ No deprecation warnings at runtime
  ✓ / ✗ Zero catalog anti-patterns remaining (<list remaining if any>)

## Baseline comparison
| # | Method | Path | Before | After | Result |
|---|---|---|---|---|---|

## Recommended follow-ups
- <items left out of scope, e.g. major dependency upgrades>
================================
```

Use ✗ for any check that did not pass, followed by the reason.
