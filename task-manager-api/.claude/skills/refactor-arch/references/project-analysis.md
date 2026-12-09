# Project Analysis Heuristics

Knowledge base for **Phase 1 (Analysis)**. Goal: an accurate picture of the project **before touching anything** — stack, database, architecture, endpoints — plus a **behavior baseline** that Phase 3 uses to prove nothing broke.

Work through the steps in order. Every value printed in the summary must come from evidence (a manifest line, an import, a file), never from a guess.

---

## Step 1 — Inventory the files

List the project tree and **ignore** generated or vendored content:

```
.git/  node_modules/  .venv/  venv/  env/  __pycache__/  .pytest_cache/  dist/  build/
instance/  coverage/  .claude/  *.db  *.sqlite*  *.pyc  *.log  lock files (for counting only)
```

Record:
- **Source files analyzed:** files with code extensions (`.py`, `.js`, `.ts`, `.mjs`, `.cjs`, `.java`, `.go`, `.rb`, `.php`, `.cs`…). Count them exactly; empty `__init__.py` files count but say so if they dominate.
- **Lines of code:** total of those files (e.g. `wc -l`), reported as approximate (`~780 lines`).
- **Manifests and docs:** `requirements.txt`, `pyproject.toml`, `Pipfile`, `package.json`, `package-lock.json`, `pom.xml`, `go.mod`, `composer.json`, `Gemfile`, `README*`, request collections (`*.http`, Postman files).

## Step 2 — Detect the language

| Evidence | Language |
|---|---|
| `requirements.txt`, `pyproject.toml`, `Pipfile`, `setup.py`, `*.py` | Python |
| `package.json` + `*.js`/`*.mjs`/`*.cjs` | JavaScript (Node.js) |
| `package.json` + `tsconfig.json` / `*.ts` | TypeScript (Node.js) |
| `pom.xml`, `build.gradle`, `*.java` | Java |
| `go.mod`, `*.go` | Go |
| `composer.json`, `*.php` | PHP |
| `Gemfile`, `*.rb` | Ruby |
| `*.csproj`, `*.sln`, `*.cs` | C# |

If several apply, the language of the entry point wins. Record the runtime version available in the environment (`python3 --version`, `node -v`) — it matters for deprecated-API checks (AP-17).

## Step 3 — Detect the framework (with version)

Confirm with **both** the manifest and an import/usage in code.

| Framework | Manifest signal | Code signal |
|---|---|---|
| Flask | `flask` | `from flask import Flask`, `Flask(__name__)`, `@app.route`, `Blueprint` |
| FastAPI | `fastapi` | `FastAPI()`, `@app.get` with type hints |
| Django | `django` | `manage.py`, `settings.py`, `urls.py` |
| Express | `express` | `require('express')` / `import express`, `app.get(...)`, `express.Router()` |
| Fastify / Koa / NestJS | `fastify` / `koa` / `@nestjs/core` | `fastify()`, `new Koa()`, `@Controller()` |
| Spring Boot | `spring-boot-starter-web` | `@RestController` |
| Laravel / Rails | `laravel/framework` / `rails` | `routes/web.php` / `config/routes.rb` |

**Version:** take the exact pin from the manifest (`flask==3.1.1`). For ranges (`"express": "^4.18.2"`) read the **lockfile** for the resolved version (`package-lock.json` → `node_modules/express` → `version`). Report the resolved one.

**Dependencies line:** list the direct runtime dependencies other than the framework (e.g. `flask-cors`, `flask-sqlalchemy`, `sqlite3`). Note any that are declared but never imported (input for AP-22).

## Step 4 — Detect the database

| Evidence | Database / access style |
|---|---|
| `import sqlite3`, `sqlite3.connect(...)` | SQLite, raw SQL |
| `require('sqlite3')`, `new sqlite3.Database(...)` | SQLite, raw SQL (callback API) |
| `better-sqlite3`, `node:sqlite` | SQLite, raw SQL (sync API) |
| `flask_sqlalchemy`, `SQLAlchemy()`, `db.Model` | ORM (SQLAlchemy); engine from `SQLALCHEMY_DATABASE_URI` |
| `psycopg2`, `pg`, `mysql`, `mysql2`, `pymongo`, `mongoose` | PostgreSQL / MySQL / MongoDB |
| `prisma/schema.prisma`, `sequelize`, `typeorm` | ORM on the configured engine |

Also record:
- **Location:** file path (`loja.db`, `sqlite:///tasks.db` → Flask-SQLAlchemy 3 puts it under `instance/`), `:memory:` (state resets on every boot), or a connection URI.
- **Tables:** from `CREATE TABLE` statements, ORM models (`__tablename__`, `class X(db.Model)`), or schema files. List them by name.
- **Seed:** where initial data comes from (inline on first connection, a `seed.py`, seed SQL) and whether it must be run manually before boot.

## Step 5 — Describe the domain

One line: what the application is for, plus its main entities. Derive it from table/entity names, route paths and the README — e.g. "E-commerce API (produtos, pedidos, usuários)", "LMS API with checkout (courses, enrollments, payments)", "Task Manager API (tasks, users, categories)".

## Step 6 — Map the current architecture

For each source file, write its **actual** role(s), judged by what the code does, not by the file name:

| File | Actual responsibilities |
|---|---|
| `app.py` | entry point, routing, inline SQL endpoints |
| `models.py` | data access + business rules + serialization (4 domains) |

Then classify the project (this drives the Phase 3 plan in `mvc-guidelines.md`):

| Class | Signals |
|---|---|
| **Monolith** | Few files; routing, SQL and rules mixed; God class/module; no layer folders |
| **Partially layered** | Layer folders exist (`models/`, `routes/`, `services/`, `utils/`) but responsibilities leak (fat routes, unused services/helpers, SQL in routes) |
| **MVC** | Thin controllers, models own data and rules, routes only wire |

To detect "layers that exist but are not used", grep each function/class defined in `models/`, `services/`, `utils/` across the project and count call sites.

## Step 7 — Inventory the endpoints

Find every route:

| Stack | Patterns |
|---|---|
| Flask | `@app.route(...)`, `@bp.route(...)`, `@app.get/post/...`, `app.add_url_rule(path, endpoint, view, methods=[...])`; combine with `Blueprint(..., url_prefix=...)` |
| Express | `app.get/post/put/patch/delete(path, ...)`, `router.<method>(...)` + `app.use(prefix, router)` |
| FastAPI | `@app.get(...)`, `APIRouter(prefix=...)` |

Produce a table `METHOD path → handler (file:line)`. Cross-check with request collections (`*.http`) and README examples, which also give valid sample payloads.

## Step 8 — Capture the behavior baseline

This is what Phase 3 compares against. **Do it before any modification.**

1. **Set up an isolated environment** following the README (and the defaults below if it says nothing):
   - Python: `python3 -m venv .venv && .venv/bin/pip install -r requirements.txt` (`.venv/` must be git-ignored; check `.gitignore`).
   - Node: `npm ci` (or `npm install` without a lockfile).
   - Run the seed if the README requires it (e.g. `python seed.py`).
2. **Protect existing data:** if the app uses a database file, copy it aside first and restore it after the baseline, so the baseline does not leave the project in a different state. Never commit `.db` files.
3. **Start the app in the background** with the original start command, with warnings visible (`python -W default app.py`; Node shows deprecation warnings by default). Capture the log. Wait until the port answers.
4. **Exercise every endpoint** with `curl` (or an equivalent), using realistic payloads from `*.http`/README/seed data:
   - reads first (`GET`), then creates (`POST`), updates (`PUT/PATCH`), and **destructive endpoints last** (`DELETE`, resets) — on records the baseline itself created whenever possible;
   - for each endpoint include at least one success case and, where cheap, one not-found or invalid case (`/resource/999`, missing field).
5. **Record** for each call: method, path, input summary, HTTP status, and a short signature of the body (top-level keys or first characters). Note anything abnormal (500s, tracebacks, secrets in responses) — it is evidence for Phase 2.
6. **Collect dependency signals** for AP-17: install-time `deprecated` warnings, runtime `DeprecationWarning`s from the log, and — if available or installable inside the project environment — `npm audit` / `pip-audit -r requirements.txt`.
7. **Stop the app** and restore the database file if you backed it up.
8. **Keep the baseline table** in the conversation and also write it to a temporary file **outside the project** (e.g. the OS temp dir) so Phase 3 can re-run the same calls.

If the app **cannot boot** in its original state, say so in the summary, record the error, and continue with static analysis only; Phase 3 must then at least reach a booting state.

---

## Phase 1 output format

Print exactly this block (values are examples):

```
================================
PHASE 1: PROJECT ANALYSIS
================================
Language:      Python 3.13
Framework:     Flask 3.1.1
Dependencies:  flask-cors
Domain:        E-commerce API (produtos, pedidos, usuários)
Architecture:  Monolith — routing, SQL and business rules mixed in 4 files, no layers
Source files:  4 files analyzed (~780 lines)
Database:      SQLite (loja.db, raw SQL via sqlite3), created on first boot with seed
DB tables:     produtos, usuarios, pedidos, itens_pedido
Endpoints:     21 (see baseline)
================================

## Architecture map
| File | Actual responsibilities |
|---|---|
| app.py | ... |

## Behavior baseline (original code)
Start command: python app.py  →  boots OK on :5000
| # | Method | Path | Input | Status | Body signature |
|---|---|---|---|---|---|
| 1 | GET | /produtos | — | 200 | {dados:[10 items], sucesso} |
| ... |
Runtime warnings: none | <list>
Dependency audit: <tool> → <summary> | not run (<reason>)
================================
```
