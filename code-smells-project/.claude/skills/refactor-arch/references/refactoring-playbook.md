# Refactoring Playbook

Knowledge base for **Phase 3 (Refactoring)**. Each transformation `T-xx` fixes one or more anti-patterns from `anti-patterns-catalog.md` and shows a concrete **before → after**. Examples are given in Python (Flask) and JavaScript (Express); for other stacks apply the same shape with the stack's idioms.

## Ground rules

1. **Keep the external contract.** Routes, HTTP methods, request field names, response shapes (including envelope keys like `dados`/`data`, `erro`/`error`, `sucesso`) and success status codes must stay the same. Clients must not notice the refactor.
   - **Allowed contract changes are security fixes only** (T-03, T-04, T-05): removing password fields from responses, requiring auth on admin endpoints, rejecting invalid input with 400 instead of crashing with 500. List every such change in the Phase 3 summary as *intentional*.
2. **Do not add dependencies unless necessary.** Prefer the standard library and what the framework already ships (e.g. `werkzeug.security` with Flask, `node:crypto` with Node).
3. **Apply in this order**, booting the app after each group to catch breakage early:
   1. Config and secrets (T-02) → 2. Data access and models (T-01, T-03, T-08, T-09, T-10) → 3. Business logic into models/services (T-07, T-13, T-16) → 4. Controllers and routes (T-06, T-11) → 5. Error handling (T-12) → 6. Security of endpoints (T-04, T-05) → 7. Deprecated APIs (T-14) → 8. Async cleanup (T-15) → 9. Low-severity cleanups (T-17).
4. **One transformation at a time, then verify.** If a step breaks boot or an endpoint, fix it before moving on.

## Index

| ID | Transformation | Fixes |
|---|---|---|
| T-01 | Parameterize queries | AP-01 |
| T-02 | Extract configuration to a settings module (env-based) | AP-02, AP-07 |
| T-03 | Hash passwords and remove them from responses | AP-03 |
| T-04 | Protect sensitive endpoints | AP-04 |
| T-05 | Stop leaking sensitive data in logs and responses | AP-05 |
| T-06 | Split a God Class/Module into MVC layers | AP-06, AP-09 |
| T-07 | Move business logic out of controllers and raw data access | AP-08 |
| T-08 | Replace global state with injected dependencies | AP-10, AP-11 |
| T-09 | Make multi-step writes atomic | AP-12 |
| T-10 | Eliminate N+1 queries | AP-13 |
| T-11 | Centralize input validation | AP-14 |
| T-12 | Centralize error handling | AP-15 |
| T-13 | Consolidate duplicated logic into the model | AP-16 |
| T-14 | Replace deprecated APIs and dependencies | AP-17 |
| T-15 | Flatten callbacks with async/await | AP-19 |
| T-16 | Extract side effects into a service | AP-18 |
| T-17 | Low-severity cleanups | AP-20, AP-21, AP-22, AP-23, AP-24 |

---

## T-01 — Parameterize queries (AP-01)

**Before (Python):**
```python
cursor.execute("SELECT * FROM users WHERE email = '" + email + "' AND password = '" + pwd + "'")

query = "SELECT * FROM products WHERE 1=1"
if term:
    query += " AND name LIKE '%" + term + "%'"
cursor.execute(query)
```

**After:**
```python
cursor.execute("SELECT * FROM users WHERE email = ?", (email,))

query, params = "SELECT * FROM products WHERE 1=1", []
if term:
    query += " AND name LIKE ?"
    params.append(f"%{term}%")
cursor.execute(query, params)
```

**JavaScript:**
```js
// before
db.get(`SELECT * FROM courses WHERE id = ${id}`, cb);
// after
db.get("SELECT * FROM courses WHERE id = ?", [id], cb);
```

**Arbitrary SQL endpoints** (raw SQL received from the client) cannot be parameterized: they must be removed or locked down (T-04).

---

## T-02 — Extract configuration to a settings module (AP-02, AP-07)

All secrets and environment-dependent values move to one config module that reads the environment. The app must **still boot with no environment variables set** (development defaults), but never ship real secrets as defaults.

**Before:**
```python
app.config["SECRET_KEY"] = "my-super-secret-123"
app.config["DEBUG"] = True
app.run(host="0.0.0.0", port=5000, debug=True)
```

**After — `config/settings.py`:**
```python
import os
import secrets

class Settings:
    SECRET_KEY = os.getenv("SECRET_KEY") or secrets.token_hex(32)   # random per boot if unset
    DEBUG = os.getenv("FLASK_DEBUG", "false").lower() == "true"     # off by default
    HOST = os.getenv("HOST", "127.0.0.1")
    PORT = int(os.getenv("PORT", "5000"))
    DATABASE_PATH = os.getenv("DATABASE_PATH", "app.db")
    ADMIN_TOKEN = os.getenv("ADMIN_TOKEN")                           # None = admin endpoints disabled
```
```python
# app.py
app.config.from_object(Settings)
app.run(host=Settings.HOST, port=Settings.PORT, debug=Settings.DEBUG)
```

**JavaScript — `src/config/index.js`:**
```js
const crypto = require("node:crypto");

module.exports = Object.freeze({
  port: Number(process.env.PORT) || 3000,
  paymentGatewayKey: process.env.PAYMENT_GATEWAY_KEY || "",   // empty = gateway disabled/simulated
  smtpUser: process.env.SMTP_USER || "",
  adminToken: process.env.ADMIN_TOKEN || null,
  sessionSecret: process.env.SESSION_SECRET || crypto.randomBytes(32).toString("hex"),
});
```

Also create a `.env.example` listing every variable (no real values) and keep the port/host the app used before so the baseline still matches.

---

## T-03 — Hash passwords and remove them from responses (AP-03)

**Before (Python):**
```python
self.password = hashlib.md5(pwd.encode()).hexdigest()
...
def to_dict(self):
    return {"id": self.id, "email": self.email, "password": self.password}
```

**After:**
```python
from werkzeug.security import generate_password_hash, check_password_hash

def set_password(self, raw):
    self.password = generate_password_hash(raw)

def check_password(self, raw):
    return check_password_hash(self.password, raw)

def to_dict(self):
    return {"id": self.id, "email": self.email}      # never serialize the hash
```

For raw SQL projects, hash on insert and verify after fetching by email (never compare in SQL):
```python
row = db.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
if row is None or not check_password_hash(row["password"], raw_password):
    raise AuthError("Invalid credentials")
```

**JavaScript (no new dependency):**
```js
const crypto = require("node:crypto");

function hashPassword(raw) {
  const salt = crypto.randomBytes(16).toString("hex");
  const hash = crypto.scryptSync(raw, salt, 64).toString("hex");
  return `${salt}:${hash}`;
}

function verifyPassword(raw, stored) {
  const [salt, hash] = stored.split(":");
  const candidate = crypto.scryptSync(raw, salt, 64);
  return crypto.timingSafeEqual(candidate, Buffer.from(hash, "hex"));
}
```

**Seed data:** seeded users must be inserted through the same hashing function, so existing demo logins keep working. Remove default-password fallbacks (`raw || "123456"`): a missing password is a 400.

---

## T-04 — Protect sensitive endpoints (AP-04)

Keep the route (so it still responds), but require proof of authorization. Without credentials it answers **401/403**; with the configured token it behaves as before.

**Python — decorator:**
```python
from functools import wraps
from flask import request, current_app

def require_admin(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        expected = current_app.config.get("ADMIN_TOKEN")
        if not expected or request.headers.get("X-Admin-Token") != expected:
            raise ForbiddenError("Admin authorization required")
        return fn(*args, **kwargs)
    return wrapper
```

**JavaScript — middleware:**
```js
function requireAdmin(req, res, next) {
  if (!config.adminToken || req.get("X-Admin-Token") !== config.adminToken) {
    return next(new ForbiddenError("Admin authorization required"));
  }
  next();
}
router.get("/api/admin/financial-report", requireAdmin, reportController.financial);
```

**Other fixes in this family:**
- **Endpoints that execute raw SQL from the client:** remove the capability. Keep the route returning 403 (or remove it and document it), never execute client SQL.
- **Privilege fields from the body** (`role`, `is_admin`): ignore them on public registration; assign the default role server-side.
  ```python
  user.role = "user"            # before: user.role = data.get("role", "user")
  ```
- **Acting on behalf of an existing account** (e.g. checkout reusing a user found by email): require the password to match before reusing the account; otherwise 401.
- **Fake tokens** (`"fake-jwt-" + id`): if real auth is out of scope, keep the response field for compatibility but generate an unpredictable value (`secrets.token_urlsafe()`), and document that token verification is a recommended next step.

---

## T-05 — Stop leaking sensitive data in logs and responses (AP-05)

**Before:**
```js
console.log(`Processing card ${card} with key ${config.paymentGatewayKey}`);
```
```python
return jsonify({"status": "ok", "secret_key": SECRET_KEY, "db_path": "app.db", "debug": True})
```

**After:**
```js
const masked = `**** ${String(card).slice(-4)}`;
logger.info(`Processing payment for card ${masked}`);
```
```python
return jsonify({"status": "ok", "database": "connected", "counts": counts})   # same keys minus secrets
```

Error responses must not echo `str(e)` / `err.message` (see T-12).

---

## T-06 — Split a God Class/Module into MVC layers (AP-06, AP-09)

Target layout and layer rules are in `mvc-guidelines.md`. The move is mechanical: **routing** goes to routes/views, **request flow** to controllers, **data + rules** to models.

**Before (one class does everything):**
```js
class AppManager {
  constructor() { this.db = new sqlite3.Database(":memory:"); }
  initDb() { /* CREATE TABLE ... INSERT seed ... */ }
  setupRoutes(app) {
    app.post("/api/checkout", (req, res) => {
      this.db.get("SELECT * FROM courses WHERE id = ?", [req.body.c_id], (err, course) => {
        /* payment rule, inserts, response... */
      });
    });
  }
}
```

**After:**
```
src/
├── config/index.js              # T-02
├── database/connection.js       # creates the DB, runs schema + seed
├── models/courseModel.js        # data access + domain rules for courses
├── models/enrollmentModel.js
├── controllers/checkoutController.js
├── routes/index.js              # maps URL + method → controller
├── middlewares/errorHandler.js  # T-12
└── app.js                       # composition root: wires everything, starts server
```
```js
// models/courseModel.js
class CourseModel {
  constructor(db) { this.db = db; }
  findActiveById(id) { return get(this.db, "SELECT * FROM courses WHERE id = ? AND active = 1", [id]); }
}

// controllers/checkoutController.js
function makeCheckoutController({ courseModel, checkoutService }) {
  return {
    async checkout(req, res) {
      const result = await checkoutService.checkout(req.body);
      res.status(200).json({ msg: "Sucesso", enrollment_id: result.enrollmentId });
    },
  };
}

// routes/index.js
router.post("/api/checkout", asyncHandler(checkoutController.checkout));
```

**SQL in the entry point or controllers** (AP-09) moves into the corresponding model; the controller calls a model method instead.

---

## T-07 — Move business logic out of controllers and raw data access (AP-08)

Business rules belong to the **model layer** (model classes or domain services next to them). Controllers orchestrate; data-access functions only read/write.

**Before (rules inside a data-access function / handler):**
```python
def create_order(user_id, items):
    total = 0
    for item in items:
        product = cursor.execute("SELECT * FROM products WHERE id = ?", (item["product_id"],)).fetchone()
        if product["stock"] < item["quantity"]:
            return {"error": "Insufficient stock"}
        total += product["price"] * item["quantity"]
    ...
```

**After:**
```python
# models/order_model.py
class OrderModel:
    def __init__(self, db, product_model):
        self.db, self.products = db, product_model

    def create(self, user_id, items):
        validate_order_items(items)                      # T-11
        with self.db:                                    # T-09: atomic
            total = 0
            for item in items:
                product = self.products.reserve_stock(item["product_id"], item["quantity"])
                total += product["price"] * item["quantity"]
            order_id = self._insert_order(user_id, total, items)
        return {"pedido_id": order_id, "total": total}

# controllers/order_controller.py
def create_order():
    data = request.get_json(silent=True) or {}
    result = order_model.create(data.get("usuario_id"), data.get("itens", []))
    notifications.order_created(result["pedido_id"], data.get("usuario_id"))   # T-16
    return jsonify({"dados": result, "sucesso": True, "mensagem": "Pedido criado com sucesso"}), 201
```

Same idea for computed rules (discount tiers, overdue status, payment approval): one named function in the model layer, called by whoever needs it.

---

## T-08 — Replace global state with injected dependencies (AP-10, AP-11)

**Before (Python):**
```python
db_connection = None

def get_db():
    global db_connection
    if db_connection is None:
        db_connection = sqlite3.connect("app.db", check_same_thread=False)
    return db_connection
```

**After — one connection per request via the app context:**
```python
# database/connection.py
import sqlite3
from flask import g, current_app

def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(current_app.config["DATABASE_PATH"])
        g.db.row_factory = sqlite3.Row
    return g.db

def close_db(_exc=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()

def init_app(app):
    app.teardown_appcontext(close_db)
```

**JavaScript — create infrastructure once in the composition root, inject it:**
```js
// before
class AppManager { constructor() { this.db = new sqlite3.Database(":memory:"); } }

// after (app.js)
const db = createDatabase(config);           // single owner of the connection
const courseModel = new CourseModel(db);     // injected
const checkoutService = new CheckoutService({ db, courseModel, paymentGateway });
```

> In-memory databases (`:memory:`) live only as long as their connection: keep **one** connection, created in the composition root and injected — do not open a new one per request.

**Mutable module-level caches/counters:** delete them if unused; otherwise wrap them in an object with explicit limits that is created in the composition root and injected.

---

## T-09 — Make multi-step writes atomic (AP-12)

**Python (sqlite3 connection as context manager = commit or rollback):**
```python
with db:
    cur = db.execute(
        "UPDATE products SET stock = stock - ? WHERE id = ? AND stock >= ?",
        (qty, product_id, qty),
    )
    if cur.rowcount == 0:
        raise ValidationError("Insufficient stock")      # rolls back everything
    db.execute("INSERT INTO order_items (...) VALUES (?, ?, ?)", (...))
```
The conditional `UPDATE ... WHERE stock >= ?` removes the check-then-act race.

**JavaScript (sqlite3, promisified helpers from T-15):**
```js
async function inTransaction(db, work) {
  await run(db, "BEGIN");
  try {
    const result = await work();
    await run(db, "COMMIT");
    return result;
  } catch (err) {
    await run(db, "ROLLBACK");
    throw err;
  }
}

const enrollmentId = await inTransaction(db, async () => {
  const { lastID } = await run(db, "INSERT INTO enrollments (user_id, course_id) VALUES (?, ?)", [userId, courseId]);
  await run(db, "INSERT INTO payments (enrollment_id, amount, status) VALUES (?, ?, ?)", [lastID, price, "PAID"]);
  return lastID;
});
```

**Unsafe deletes:** check existence first (404 if missing) and delete or detach dependent rows in the same transaction.

**Promised compensations** (e.g. "cancelled → restock"): implement them inside the same transaction as the status change.

---

## T-10 — Eliminate N+1 queries (AP-13)

**Before:**
```python
orders = db.execute("SELECT * FROM orders").fetchall()
for order in orders:
    items = db.execute("SELECT * FROM order_items WHERE order_id = ?", (order["id"],)).fetchall()
    for item in items:
        product = db.execute("SELECT name FROM products WHERE id = ?", (item["product_id"],)).fetchone()
```

**After — one JOIN, grouped in memory:**
```python
rows = db.execute("""
    SELECT o.*, i.product_id, i.quantity, i.unit_price, p.name AS product_name
    FROM orders o
    LEFT JOIN order_items i ON i.order_id = o.id
    LEFT JOIN products p   ON p.id = i.product_id
    ORDER BY o.id
""").fetchall()

orders = {}
for r in rows:
    order = orders.setdefault(r["id"], {"id": r["id"], "status": r["status"], "itens": []})
    if r["product_id"] is not None:
        order["itens"].append({"produto_id": r["product_id"], "produto_nome": r["product_name"] or "Desconhecido",
                               "quantidade": r["quantity"], "preco_unitario": r["unit_price"]})
result = list(orders.values())
```

**SQLAlchemy — eager loading and aggregation:**
```python
from sqlalchemy import select, func
from sqlalchemy.orm import joinedload

tasks = db.session.execute(
    select(Task).options(joinedload(Task.user), joinedload(Task.category))
).scalars().all()

counts = dict(db.session.execute(
    select(Task.status, func.count()).group_by(Task.status)
).all())                                  # replaces one COUNT query per status
```

Keep the **same output shape and ordering** as before (add `ORDER BY` when the old code relied on insertion order).

---

## T-11 — Centralize input validation (AP-14)

**Before:**
```python
if data["priority"] < 1 or data["priority"] > 5:      # crashes with "alta"
    return jsonify({"error": "Invalid priority"}), 400
```

**After — validators in the model layer raise a domain error, mapped to 400 by T-12:**
```python
# models/validators.py
def require_int_in_range(value, field, lo, hi):
    try:
        number = int(value)
    except (TypeError, ValueError):
        raise ValidationError(f"{field} must be an integer")
    if not lo <= number <= hi:
        raise ValidationError(f"{field} must be between {lo} and {hi}")
    return number
```
```python
# controller
data = request.get_json(silent=True)
if not isinstance(data, dict):
    raise ValidationError("Invalid data")
task.priority = require_int_in_range(data["priority"], "priority", MIN_PRIORITY, MAX_PRIORITY)
```

**JavaScript:**
```js
function requireFields(body, fields) {
  const missing = fields.filter((f) => body?.[f] === undefined || body?.[f] === "");
  if (missing.length) throw new ValidationError(`Missing fields: ${missing.join(", ")}`);
}
```

Create and update must call the **same** validators. Reject domain-invalid values (negative quantities, unknown statuses) with 400. Keep existing error message texts where clients may depend on them.

---

## T-12 — Centralize error handling (AP-15)

**Before:** every handler has its own `try/except Exception: return jsonify({"erro": str(e)}), 500`.

**After — Python:**
```python
# middlewares/error_handler.py
import logging
from flask import jsonify
from werkzeug.exceptions import HTTPException

log = logging.getLogger(__name__)

class AppError(Exception):
    status = 500
    def __init__(self, message, status=None):
        super().__init__(message)
        self.message = message
        if status:
            self.status = status

class ValidationError(AppError): status = 400
class AuthError(AppError):       status = 401
class ForbiddenError(AppError):  status = 403
class NotFoundError(AppError):   status = 404

def register_error_handlers(app):
    @app.errorhandler(AppError)
    def handle_app_error(err):
        return jsonify({"erro": err.message, "sucesso": False}), err.status   # keep the project's envelope keys

    @app.errorhandler(Exception)
    def handle_unexpected(err):
        if isinstance(err, HTTPException):        # keep Flask's 404/405/415 behavior
            return err
        log.exception("Unhandled error")
        return jsonify({"erro": "Erro interno", "sucesso": False}), 500
```
Handlers become straight-line code: `raise NotFoundError("Produto não encontrado")`.

**After — Express:**
```js
// middlewares/errorHandler.js
const asyncHandler = (fn) => (req, res, next) => Promise.resolve(fn(req, res, next)).catch(next);

function errorHandler(err, req, res, _next) {
  const status = err.status || 500;
  if (status >= 500) logger.error(err);
  res.status(status).send(status >= 500 ? "Erro interno" : err.message);   // keep the project's response format
}
module.exports = { asyncHandler, errorHandler };

// app.js — register LAST
app.use(errorHandler);
```

Replace bare `except:` with specific exceptions; never ignore `err` in callbacks.

---

## T-13 — Consolidate duplicated logic into the model (AP-16)

**Before — the same rule in several handlers, while the model already has it unused:**
```python
# repeated in 6 route functions
if t.due_date and t.due_date < datetime.utcnow() and t.status not in ("done", "cancelled"):
    data["overdue"] = True
```

**After — one source of truth, reused everywhere:**
```python
# models/task.py
def is_overdue(self, now=None):
    now = now or datetime.now(timezone.utc).replace(tzinfo=None)
    return bool(self.due_date and self.due_date < now and self.status not in CLOSED_STATUSES)

def to_dict(self, include_overdue=False):
    data = {...}
    if include_overdue:
        data["overdue"] = self.is_overdue()
    return data
```
```python
# controller
return jsonify([t.to_dict(include_overdue=True) for t in tasks]), 200
```

Same for row→dict mappings: one `_row_to_dict(row)` helper per model. Delete abstractions that remain unused after consolidation.

---

## T-14 — Replace deprecated APIs and dependencies (AP-17)

Use the lookup table in `anti-patterns-catalog.md` (AP-17). Common cases:

```python
# before
created_at = db.Column(db.DateTime, default=datetime.utcnow)
task = Task.query.get(task_id)
# after
from datetime import datetime, timezone
def utcnow():
    return datetime.now(timezone.utc).replace(tzinfo=None)   # keeps naive UTC values compatible with existing rows
created_at = db.Column(db.DateTime, default=utcnow)
task = db.session.get(Task, task_id)
```

```js
// before
const data = new Buffer(str);
// after
const data = Buffer.from(str);
```

**Dependencies:**
- **Vulnerable pins** (`pip-audit`, `npm audit`): bump to the latest patch/minor of the same major — low risk. Re-run the audit afterwards.
- **Unused dependencies:** remove them from the manifest (also AP-22).
- **Unmaintained packages / major upgrades** (e.g. `sqlite3` → `better-sqlite3`/`node:sqlite`, Express 4 → 5): do it only if the replacement installs and boots in the current runtime and every baseline endpoint still passes. If not, keep the dependency and record it in the Phase 3 summary as a **recommended follow-up** — a working app beats a half-migrated one.

---

## T-15 — Flatten callbacks with async/await (AP-19)

**Before:**
```js
db.get("SELECT ...", [id], (err, course) => {
  db.get("SELECT ...", [email], (err, user) => {
    db.run("INSERT ...", [user.id, id], function (err) {
      db.run("INSERT ...", [this.lastID, course.price], function (err) {
        res.json({ ok: true });
      });
    });
  });
});
```

**After — small promise helpers for callback-style drivers:**
```js
// database/query.js
const get = (db, sql, params = []) =>
  new Promise((resolve, reject) => db.get(sql, params, (err, row) => (err ? reject(err) : resolve(row))));
const all = (db, sql, params = []) =>
  new Promise((resolve, reject) => db.all(sql, params, (err, rows) => (err ? reject(err) : resolve(rows))));
const run = (db, sql, params = []) =>
  new Promise((resolve, reject) =>
    db.run(sql, params, function (err) { err ? reject(err) : resolve({ lastID: this.lastID, changes: this.changes }); }));

module.exports = { get, all, run };
```
```js
const course = await get(db, "SELECT ...", [id]);
const user = await get(db, "SELECT ...", [email]);
const enrollmentId = await inTransaction(db, async () => { /* T-09 */ });
res.json({ ok: true });
```

Manual "pending counters" for parallel callbacks become `await Promise.all(...)` (or a single JOIN, T-10).

---

## T-16 — Extract side effects into a service (AP-18)

**Before:**
```python
order = create_order(...)
print("SENDING EMAIL: order created")
print("SENDING SMS: order received")
```

**After:**
```python
# services/notification_service.py
import logging
log = logging.getLogger(__name__)

class NotificationService:
    def order_created(self, order_id, user_id):
        log.info("Notify user %s: order %s created", user_id, order_id)   # real channel plugs in here

# controller
notifications.order_created(result["pedido_id"], user_id)
```

The service is created in the composition root and injected (T-08). If a notification service already exists but is unused, wire it in instead of writing a new one; remove hardcoded credentials from it (T-02).

---

## T-17 — Low-severity cleanups (AP-20 to AP-24)

**Magic numbers / inline enumerations → named constants (AP-20):**
```python
# before
if revenue > 10000: discount = revenue * 0.1
# after — models/constants.py
DISCOUNT_TIERS = [(10_000, 0.10), (5_000, 0.05), (1_000, 0.02)]
VALID_ORDER_STATUSES = ("pendente", "aprovado", "enviado", "entregue", "cancelado")
```

**Naming (AP-21)** — rename internals, keep the public contract:
```js
// before
let u = req.body.usr; let e = req.body.eml; let cc = req.body.card;
// after
const { usr: userName, eml: email, pwd: password, c_id: courseId, card: cardNumber } = req.body;
```
```python
def get_product(product_id):   # before: def get_product(id) — shadows the builtin
```

**Unused imports/dependencies (AP-22):** delete them; re-run the app.

**Logging (AP-23):**
```python
import logging
log = logging.getLogger(__name__)
log.info("Product %s created", product_id)        # before: print("Product created: " + str(id))
```
```js
const logger = { info: (...a) => console.log("[INFO]", ...a), error: (...a) => console.error("[ERROR]", ...a) };
```

**Idioms (AP-24):**
```python
return self.role == "admin"                         # before: if ...: return True else: return False
isinstance(tags, list)                              # before: type(tags) == list
```
```js
const config = ...;                                 // before: let config = ...
// arrow functions instead of `const self = this`
```
