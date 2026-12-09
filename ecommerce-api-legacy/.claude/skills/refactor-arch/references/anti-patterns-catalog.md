# Anti-Patterns Catalog

Knowledge base for **Phase 2 (Audit)**. Every finding in the audit report MUST map to one entry of this catalog (or to `AP-00` when nothing fits).

## How to use this catalog

1. **Scan with the detection signals.** Each entry lists concrete signals (code shapes, grep patterns, runtime evidence). Use them as search starting points, never as proof.
2. **Confirm by reading the code.** A grep hit is a *candidate*. Open the file, read the surrounding lines, and check the "Not a finding" list before reporting.
3. **Report exact locations.** Every finding needs `file:line` or `file:start-end`. When the same anti-pattern appears in several places, report it **once**, listing all locations (e.g. `models.py:28, 48, 110`).
4. **Use the catalog severity.** Do not upgrade or downgrade except where an entry says so explicitly.
5. **Stay stack-agnostic.** Signals are given for Python and JavaScript/TypeScript as examples. For other stacks, look for the *equivalent shape* described in "What it is".

### Severity scale

| Severity | Meaning |
|---|---|
| **CRITICAL** | Severe security or architecture failure: exposes sensitive data, allows unauthorized actions, or completely breaks separation of responsibilities. |
| **HIGH** | Strong MVC/SOLID violation that makes maintenance and testing very hard, or a production-unsafe configuration. |
| **MEDIUM** | Standardization problems, duplication, moderate performance bottlenecks, missing validation, obsolete APIs. |
| **LOW** | Readability: naming, magic numbers, dead imports, non-idiomatic code. |

### Index

| ID | Anti-pattern | Severity |
|---|---|---|
| AP-01 | SQL Injection | CRITICAL |
| AP-02 | Hardcoded Secrets | CRITICAL |
| AP-03 | Insecure Password Handling | CRITICAL |
| AP-04 | Missing Authentication / Authorization | CRITICAL |
| AP-05 | Sensitive Data Exposure (logs and responses) | CRITICAL |
| AP-06 | God Class / God Module | CRITICAL |
| AP-07 | Debug Mode Enabled for Production | HIGH |
| AP-08 | Misplaced Business Logic (Fat Controller / Smart Data Layer) | HIGH |
| AP-09 | Layer Bypass | HIGH |
| AP-10 | Global Mutable State | HIGH |
| AP-11 | Tight Coupling (no Dependency Injection) | HIGH |
| AP-12 | Data Integrity Risks (non-atomic writes, unsafe deletes) | HIGH |
| AP-13 | N+1 Queries | MEDIUM |
| AP-14 | Missing or Inconsistent Input Validation | MEDIUM |
| AP-15 | Scattered or Swallowed Error Handling | MEDIUM |
| AP-16 | Duplicated Logic / Ignored Abstractions | MEDIUM |
| AP-17 | Deprecated APIs and Obsolete Dependencies | MEDIUM |
| AP-18 | Side Effects Inline in Request Handlers | MEDIUM |
| AP-19 | Callback Hell / Deep Nesting | MEDIUM |
| AP-20 | Magic Numbers and Hardcoded Enumerations | LOW |
| AP-21 | Poor Naming | LOW |
| AP-22 | Unused Imports and Dependencies | LOW |
| AP-23 | Print/Console as Logging | LOW |
| AP-24 | Non-idiomatic / Verbose Code | LOW |

---

## CRITICAL

### AP-01 — SQL Injection

**What it is:** SQL text built by concatenating or interpolating values that come from the request (or from any variable), instead of using bound parameters.

**Detection signals:**
- Python: `execute(` whose argument contains `+`, `%`, `.format(` or an f-string with variables.
  - grep: `execute\(.*(\+|%|\.format\(|f["'])`
  - Also multi-line builds: `query = "SELECT ..."` followed by `query += "... '" + var + "'"`.
- JavaScript: `db.run|get|all|query|exec(` with template literals `` `...${var}...` `` or `+` concatenation.
- Any "admin" endpoint that receives raw SQL from the request body and executes it (also report AP-04).

**Not a finding:**
- Placeholders with a separate parameters argument: `execute("... WHERE id = ?", (id,))`, `db.get("... = ?", [id])`.
- ORM expression APIs, even with f-strings **inside the bound value**: `Model.title.like(f"%{q}%")` (SQLAlchemy binds it as a parameter).
- Interpolation of constants that never come from input (e.g. a hardcoded table name). Still worth an AP-24 note only if it hurts readability.

**Impact to report:** authentication bypass (`' OR 1=1 --`), data exfiltration, data destruction.

---

### AP-02 — Hardcoded Secrets

**What it is:** credentials, keys or tokens written as literals in source code.

**Detection signals:**
- Assignments to names containing `secret`, `key`, `password`, `passwd`, `pwd`, `pass`, `token`, `api_key`, `credential` with a string literal value.
  - grep (case-insensitive): `(secret|password|passw|pwd|token|api_?key)\w*\s*[:=]\s*["'][^"']+["']`
- Framework config set from literals: `app.config["SECRET_KEY"] = "..."`.
- Literal values with known key formats: `pk_live_`, `sk_live_`, `AKIA`, `ghp_`, `xox`.
- SMTP / DB connection settings with user and password inline.

**Not a finding:**
- Values read from environment or a secrets manager: `os.environ[...]`, `os.getenv(...)`, `process.env.X`.
- Obvious test fixtures inside test folders, or seed data for local development (seed *user passwords* are covered by AP-03 if stored in plaintext).

---

### AP-03 — Insecure Password Handling

**What it is:** passwords stored or compared without a proper password-hashing algorithm, or password fields returned by the API.

**Detection signals:**
- Plaintext: password columns written directly from input (`INSERT ... senha/password ...` with the raw value) and compared with `==` or in a SQL `WHERE password = ...`.
- Weak hashing: `md5`, `sha1`, unsalted `sha256` used on passwords (`hashlib.md5(pwd...)`, `crypto.createHash('md5')`).
- Homemade "crypto": functions that base64/encode/loop over the password (`Buffer.from(pwd).toString('base64')`, custom loops).
- Default password fallbacks: `password or "123456"`, `p || "123456"`.
- Exposure: serializers (`to_dict`, `toJSON`, manual dict building) that include `password`/`senha`/`pass`, returned by list/detail/login endpoints.

**Not a finding:** `bcrypt`, `argon2`, `scrypt`, `pbkdf2` with salt (e.g. `werkzeug.security.generate_password_hash`).

---

### AP-04 — Missing Authentication / Authorization

**What it is:** sensitive operations reachable by anyone, or identity/role decided by data the client controls.

**Detection signals:**
- Routes with `admin`, `reset`, `query`, `report`, `financial`, `delete` in the path and no auth check (no decorator/middleware/guard before the handler).
- Destructive endpoints (`DELETE`, bulk updates, DB reset) without any identity check.
- Privilege fields accepted from the request body on create/update: `role`, `tipo`, `is_admin`, `permissions`.
- Fake or predictable tokens: `"token-" + id`, `"fake-jwt"`, tokens never verified by any other route.
- Login endpoints that return user data but no other endpoint checks a session/token.
- Flows that act "on behalf of" a user identified only by email or id from the body, without verifying credentials (e.g. a checkout that reuses an existing account when the email matches, ignoring the password).

**Not a finding:** public read endpoints that are intentionally public (product catalog, health check) — unless they leak data (AP-05).

---

### AP-05 — Sensitive Data Exposure (logs and responses)

**What it is:** secrets or personal/financial data written to logs or returned in responses that do not need them.

**Detection signals:**
- Logs (`print`, `console.log`, `logger.*`) that interpolate card numbers, passwords, tokens or keys (`card`, `cc`, `cartao`, `cvv`, `password`, `key`).
- Health/status/debug endpoints returning `secret_key`, connection strings, file paths, `debug` flags.
- Error handlers returning `str(e)`/`err.message`/stack traces to the client (also AP-15).

**Not a finding:** masked values (`**** 4444`), or logging only non-sensitive identifiers.

---

### AP-06 — God Class / God Module

**What it is:** a single class or file that owns several of: DB connection/schema, data access, business rules, HTTP routing, serialization — usually for more than one domain.

**Detection signals:**
- One class/file containing **routing** (`app.get/post`, `@app.route`, `add_url_rule`) **and** **SQL/ORM calls** **and** business decisions (prices, discounts, stock, payment status).
- One file with functions for 3+ unrelated domains (users + products + orders + reports).
- Class names like `Manager`, `AppManager`, `Helper`, `Utils`, `Service` that do everything; constructors that open DB connections.
- Files much larger than the rest of the project (rule of thumb: > 300 lines in a small project) with mixed concerns.

**Not a finding:** a large file that is cohesive (one domain, one responsibility), e.g. a long but pure validation module.

---

## HIGH

### AP-07 — Debug Mode Enabled for Production

**What it is:** development/debug settings hardcoded on, especially when bound to all interfaces.

**Detection signals:**
- Python/Flask: `debug=True`, `app.config["DEBUG"] = True`, combined with `host="0.0.0.0"`.
- Node: `NODE_ENV` hardcoded to `development`, stack traces sent in responses, verbose error middleware always on.
- Runtime evidence: startup log says "Debugger is active", 500 responses contain HTML tracebacks.

**Impact to report:** the Werkzeug debugger allows remote code execution; tracebacks leak internals.

---

### AP-08 — Misplaced Business Logic (Fat Controller / Smart Data Layer)

**What it is:** domain rules living in the HTTP layer (routes/controllers) or inside raw data-access functions, instead of in a model/domain layer.

**Detection signals:**
- Route handlers with many `if` branches about the domain (status transitions, pricing, stock, overdue calculation, permissions) and direct ORM/SQL calls.
- Data-access functions that also compute totals, discounts, validate stock and decide outcomes.
- Payment/approval decided inline (`status = card.startsWith("4") ? "PAID" : "DENIED"`).
- Handlers longer than ~40 lines doing validation + persistence + formatting + side effects.

**Not a finding:** controllers that only parse input, call one model/service method and format the response.

---

### AP-09 — Layer Bypass

**What it is:** a layer reaching around the one it should use — typically SQL/ORM in controllers or in the entry point, while a model layer exists.

**Detection signals:**
- `get_db()`, `cursor.execute`, `db.session`, `Model.query` used inside route/controller files or `app.py`/`app.js`.
- Ad-hoc endpoints defined in the entry point with inline SQL.
- A `services/` (or similar) folder that exists but is never imported by routes/controllers.

---

### AP-10 — Global Mutable State

**What it is:** module-level variables mutated at runtime and shared across requests.

**Detection signals:**
- Python: module-level `x = None` / `{}` / `[]` later changed with `global x` or mutated in functions; a single shared DB connection with `check_same_thread=False`.
- JavaScript: top-level `let` objects/counters mutated by functions and exported (`let globalCache = {}`, `let totalRevenue = 0`).
- Caches without size limits or eviction (memory leak).
- Exported primitives expected to be "shared" (in JS, `module.exports = { counter }` exports a copy).

**Not a finding:** immutable module constants; framework-managed singletons (`db = SQLAlchemy()` initialized via `init_app`).

---

### AP-11 — Tight Coupling (no Dependency Injection)

**What it is:** classes/functions that create their own infrastructure (DB, HTTP clients, mailers) instead of receiving it.

**Detection signals:**
- `new sqlite3.Database(...)`, `sqlite3.connect(...)`, `smtplib.SMTP(...)` inside constructors or business functions.
- Modules importing a concrete global connection everywhere (`from database import get_db` in every layer).
- No way to pass a fake/mock in tests without patching modules.

---

### AP-12 — Data Integrity Risks (non-atomic writes, unsafe deletes)

**What it is:** multi-step writes without a transaction, check-then-act races, and deletes that ignore existence or related records.

**Detection signals:**
- Several `INSERT`/`UPDATE` in sequence for one business operation without `BEGIN/COMMIT/ROLLBACK` or a transaction helper (e.g. insert enrollment, then insert payment).
- Stock/balance checked in one query and decremented in another, without a lock or conditional update (`UPDATE ... SET stock = stock - ? WHERE stock >= ?`).
- `DELETE` handlers that return success without checking the row existed, or leave dependent rows orphaned (no cascade, no cleanup).
- Status changes that promise a compensation that never happens (e.g. "cancelled — restock" without restocking).

**Not a finding:** ORM relationships configured to cascade or nullify, verified by reading the model or by running the flow.

---

## MEDIUM

### AP-13 — N+1 Queries

**What it is:** one query to fetch a list, then one extra query per item (or per nested item).

**Detection signals:**
- A query call inside a `for`/`forEach`/`map` over the results of another query.
  - Python: `for row in rows:` followed by `cursor.execute(`/`Model.query.get(`/`.filter_by(` inside the loop.
  - JS: `rows.forEach(r => db.get(...))`.
- Lazy-loaded relationships accessed in loops (`len(user.tasks)` for each user).
- Many separate `COUNT(*)` queries that a single `GROUP BY` would answer.

---

### AP-14 — Missing or Inconsistent Input Validation

**What it is:** request data used without checking type, range or required fields, or validated differently in create vs update.

**Detection signals:**
- Direct indexing of request payload: `data["field"]`, `req.body.x` without presence/type checks.
- Numeric comparisons on raw input (`if priority < 1`) — breaks with strings → 500.
- `int(...)`/`float(...)`/`parseInt` on query params without `try`/validation.
- Domain-invalid values accepted (negative quantity, negative price, unknown status).
- `request.get_json()` result used without a `None` check.
- Create endpoint validates a field that the update endpoint does not.

**Runtime evidence:** invalid input produces HTTP 500 instead of 400.

---

### AP-15 — Scattered or Swallowed Error Handling

**What it is:** error handling copy-pasted per handler, errors silently ignored, or internal details sent to clients.

**Detection signals:**
- Every handler wrapped in its own `try/except Exception` returning `str(e)`.
- Bare `except:` (Python) — also catches `KeyboardInterrupt`/`SystemExit`.
- Node callbacks that receive `err` and never check it; promises without `.catch`.
- No global error handler (`@app.errorhandler`, Express error middleware `(err, req, res, next)`).
- Inconsistent error formats (plain text in some responses, JSON in others).

---

### AP-16 — Duplicated Logic / Ignored Abstractions

**What it is:** the same rule or mapping implemented in several places — often while a proper abstraction already exists and is unused.

**Detection signals:**
- Identical/near-identical blocks (row→dict mappings, overdue checks, status lists) in 3+ places.
- Methods/helpers/services defined but never called while their logic is re-implemented elsewhere.
  - Check: for each function/method defined in `models/`, `services/`, `utils/`, grep its name across the project; zero call sites + duplicated logic = finding.
- Two functions that differ only by a `WHERE` clause.

---

### AP-17 — Deprecated APIs and Obsolete Dependencies

**What it is:** use of APIs marked deprecated/legacy by the language or library, and dependencies that are unmaintained or have known vulnerabilities.

**Detection — use all three sources:**

1. **Known deprecated APIs (lookup table):**

| Stack | Deprecated / legacy | Modern equivalent |
|---|---|---|
| Python ≥ 3.12 | `datetime.utcnow()`, `datetime.utcfromtimestamp()` | `datetime.now(timezone.utc)`, `datetime.fromtimestamp(ts, timezone.utc)` |
| SQLAlchemy ≥ 2.0 | `Model.query.get(id)` / `Query.get()` | `db.session.get(Model, id)` |
| SQLAlchemy ≥ 2.0 | `Model.query.filter_by(...)` style (legacy Query API) | `db.session.execute(select(Model).filter_by(...))` |
| Flask ≥ 2.3 | `@app.before_first_request`, `flask.json.JSONEncoder`, `app.json_encoder` | app factory / `app.json` provider |
| Python | `pkg_resources` | `importlib.metadata` / `importlib.resources` |
| Node.js | `new Buffer(...)` | `Buffer.from(...)` / `Buffer.alloc(...)` |
| Node.js | `url.parse()` | `new URL()` |
| Node.js ≥ 22 | `crypto.createCipher()` (removed) | `crypto.createCipheriv()` |
| npm | `request` package | native `fetch` / `undici` |
| npm | `sqlite3` package (unmaintained, heavy deprecated native-build chain) | `better-sqlite3` or built-in `node:sqlite` |
| npm | `body-parser` as a separate dependency | `express.json()` / `express.urlencoded()` |
| Express 4 → 5 | `app.del()`, `req.param(name)`, `res.send(status)` with a number, `res.json(obj, status)` | `app.delete()`, `req.params/req.query/req.body`, `res.sendStatus()`, `res.status(s).json(obj)` |

2. **Runtime warnings:** run the app with warnings visible (`python -W default app.py`; Node prints `DeprecationWarning` by default) and exercise endpoints. Report each warning with the source line it points to.

3. **Package manager signals:** `npm ci`/`npm install` "deprecated" warnings, `npm audit`, `npm outdated`; `pip-audit -r requirements.txt` or `pip list --outdated`. Report the manifest line (`package.json:10`, `requirements.txt:3`) and the modern replacement.

**Severity rule:** MEDIUM by default. Mention known CVEs in the description; do not escalate.

**Not a finding:** a pinned but current version with no warnings or advisories.

---

### AP-18 — Side Effects Inline in Request Handlers

**What it is:** emails, SMS, push notifications, external calls or audit writes performed directly in the HTTP handler flow.

**Detection signals:**
- `print("ENVIANDO EMAIL...")`, `smtplib`, `sendmail`, HTTP client calls inside route/controller code.
- Notification logic mixed with persistence in the same function.
- A notification service class that exists but is not used, with "notifications" faked inline instead (also AP-16).

---

### AP-19 — Callback Hell / Deep Nesting

**What it is:** nested callbacks or conditionals 4+ levels deep that make control flow and error paths hard to follow.

**Detection signals:**
- JS: callbacks inside callbacks (`db.get(..., (err, x) => { db.run(..., function(err) { ...`) — count the levels.
- Manual counters to know when parallel callbacks finished (`pending--; if (pending === 0) res.json(...)`).
- Python: `if` pyramids (`if a: if b: if c: ... else ... else ...`) that could be guard clauses.

---

## LOW

### AP-20 — Magic Numbers and Hardcoded Enumerations

**Detection signals:** numeric thresholds in business rules (`> 10000`, `* 0.1`, `len(x) < 3`, `priority <= 2`, `days=7`); lists of valid statuses/categories/roles written inline in handlers; constants that exist in a module but are not used.

---

### AP-21 — Poor Naming

**Detection signals:** single-letter or cryptic names for domain values (`u`, `e`, `p`, `cc`, `cid`); API fields like `usr`, `eml`, `pwd`; shadowing builtins (`id`, `type`, `list`, `input` in Python).

**Note:** renaming **public API fields** (request/response keys) breaks clients — report it, but the refactor must keep the external contract.

---

### AP-22 — Unused Imports and Dependencies

**Detection signals:** imported names never referenced in the file; packages in `requirements.txt`/`package.json` never imported anywhere (grep each package's import name).

---

### AP-23 — Print/Console as Logging

**Detection signals:** `print(...)`/`console.log(...)` used for operational events and errors instead of a logger with levels.

---

### AP-24 — Non-idiomatic / Verbose Code

**Detection signals:**
- `if cond: return True else: return False` (return the expression).
- `type(x) == list` instead of `isinstance(x, list)`.
- JS `const self = this` alongside arrow functions; `let` for never-reassigned bindings; `var`.

---

## AP-00 — Other

Use only when a real problem fits no entry above. Pick the severity from the scale definitions and justify it in the finding description.
