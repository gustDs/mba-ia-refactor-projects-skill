# Audit Report Template

Standard format for the **Phase 2 (Audit)** output. The same content is printed in the terminal and saved as a Markdown file (path defined in `SKILL.md`). Do not change section names or their order — reports from different projects must be comparable.

## Rules

1. **Every finding maps to the catalog:** `AP-xx` from `anti-patterns-catalog.md` (or `AP-00` with a justified severity).
2. **Exact locations:** `path/from/project/root:line`, `:start-end`, or several comma-separated lines. No finding without a location. Verify line numbers against the current file before printing.
3. **One finding per anti-pattern per concern.** Several occurrences of the same problem become one finding with all locations listed. Split only when the occurrences have different impacts (e.g. SQL injection in login vs. in a search filter may stay together; hardcoded secrets in config vs. secrets returned by an endpoint are AP-02 and AP-05 — two findings).
4. **Ordering:** CRITICAL → HIGH → MEDIUM → LOW; inside a severity, by catalog ID; number findings sequentially (`F-01`, `F-02`…).
5. **Evidence:** mark `Runtime-confirmed` when Phase 1 baseline (or a safe extra request) reproduced the problem, and say how in one line. Otherwise `Static analysis`.
6. **Deprecated APIs are always assessed.** Findings of AP-17 appear in the normal list *and* in the "Deprecated APIs" table. If none exist, keep the section and write `None found` with what was checked.
7. **Language:** section headers and field labels in English (as below); description, impact and recommendation text in Brazilian Portuguese.
8. **No invented findings.** If a candidate matched a catalog "Not a finding" case, leave it out; it may be listed under "Checked and discarded" (optional, one line each).
9. The summary counts must equal the findings listed. Recount before printing.

## Template

```markdown
================================
ARCHITECTURE AUDIT REPORT
================================
Project: <project folder name>
Stack:   <Language> + <Framework version> (<database / access style>)
Files:   <N> analyzed | ~<LOC> lines of code
Architecture: <Monolith | Partially layered | MVC> — <one-line justification>
Date:    <YYYY-MM-DD>

## Summary
CRITICAL: <n> | HIGH: <n> | MEDIUM: <n> | LOW: <n>

| Severity | Count | Findings |
|---|---|---|
| CRITICAL | <n> | F-01, F-02 |
| HIGH | <n> | ... |
| MEDIUM | <n> | ... |
| LOW | <n> | ... |

## Findings

### F-01 [CRITICAL] <Catalog name> (AP-xx)
File: <path:lines>
Evidence: <Runtime-confirmed — how | Static analysis>
Description: <o que está errado, com o trecho/padrão concreto>
Impact: <consequência real: o que um atacante/usuário/mantenedor sofre>
Recommendation: <correção proposta> (Playbook: T-xx)

### F-02 [CRITICAL] ...

## Deprecated APIs
| Location | Deprecated usage | Modern equivalent |
|---|---|---|
| <path:line> | <api / package@version> | <replacement> |

## Checked and discarded (optional)
- <candidate> at <path:line> — <why it is not a finding (catalog "Not a finding" case)>

## Refactoring plan (Phase 3 preview)
Target: <layout from mvc-guidelines.md for this stack/starting point>
Planned transformations: T-xx (F-01, F-03), T-yy (F-02), ...
Intentional contract changes (security): <list, or "none">
Out of scope / recommended follow-ups: <list, or "none">

================================
Total: <N> findings
================================
```

## Example finding

```markdown
### F-01 [CRITICAL] SQL Injection (AP-01)
File: models.py:28, 48, 58, 68, 92, 110, 127, 140, 149, 174, 280, 291
Evidence: Runtime-confirmed — POST /login com email `' OR 1=1 --` autenticou como Admin.
Description: Todas as queries são montadas por concatenação de strings com valores vindos da requisição (ex.: `"... WHERE email = '" + email + "'"`).
Impact: Bypass de autenticação, leitura e destruição arbitrária de dados.
Recommendation: Usar queries parametrizadas (`?` + tupla de parâmetros) em toda a camada de dados. (Playbook: T-01)
```

## Confirmation prompt

Right after the report (terminal only, not in the saved file), stop and ask exactly:

```
Phase 2 complete. Report saved to <path>.
Proceed with refactoring (Phase 3)? [y/n]
```

Do not modify any project file until the user answers yes.
