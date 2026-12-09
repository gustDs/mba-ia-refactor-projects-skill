# MVC Architecture Guidelines

The **target architecture** for Phase 3. It defines the layers, what each one may and may not do, how they depend on each other, and the folder layout per stack. The transformations that get a project here are in `refactoring-playbook.md`.

## MVC for an HTTP API

These projects are JSON APIs, so "View" is not an HTML template: it is the layer that exposes the application over HTTP — route definitions and the shape of what is returned.

| Layer | Role in an API | Typical folder |
|---|---|---|
| **Model** | Data and domain: persistence, entities, business rules, domain validation | `models/` (+ `services/` for integrations/side effects) |
| **View / Routes** | HTTP surface: URL + method → controller, response serialization | `routes/` or `views/` |
| **Controller** | Application flow for one request: read input → call model(s) → choose response | `controllers/` |

Supporting modules (not MVC layers, but required):

| Module | Role | Typical folder/file |
|---|---|---|
| **Config** | Every environment-dependent value and secret, read from the environment | `config/` |
| **Database** | Connection lifecycle, schema creation, seed | `database/` (Python may keep a `database.py`) |
| **Middlewares** | Cross-cutting HTTP concerns: error handling, auth guards, logging | `middlewares/` |
| **Entry point (composition root)** | Creates the app, loads config, wires dependencies, registers routes and middlewares, starts the server | `app.py` / `src/app.js` |

## Dependency rule

```
Entry point ──► Routes/Views ──► Controllers ──► Models / Services ──► Database
     │                                                   ▲
     └────────────── Config (readable by all) ───────────┘
Middlewares are registered by the entry point and may raise/translate errors.
```

- Dependencies point **one way**: routes → controllers → models → database.
- A lower layer **never imports** a higher one (models do not import controllers, routes, `request`, `req`/`res`).
- Only the entry point knows about every layer; it is where concrete dependencies are created and injected.

## Responsibilities

### Model (`models/`, `services/`)
**Does:**
- All SQL/ORM access for its entity (one model per entity/aggregate).
- Business rules: totals, discounts, stock reservation, status transitions, overdue computation, payment decision.
- Domain validation (raises `ValidationError`, `NotFoundError`… — see playbook T-12).
- Serialization of an entity to a plain dict/object (`to_dict`, `_row_to_dict`) — never including secrets.
- Services: integrations and side effects (notifications, payment gateway, email), injected where needed.

**Does not:**
- Touch HTTP objects (`request`, `jsonify`, `req`, `res`, status codes).
- Read environment variables directly (receives config).
- Create its own DB connection (receives it, or gets it from the framework's app context).

### Controller (`controllers/`)
**Does:**
- Read and minimally shape the request input (body, params, query).
- Call one or a few model/service methods.
- Pick the success status code and build the response envelope expected by clients.

**Does not:**
- Contain SQL/ORM queries.
- Contain business rules (no pricing, no stock math, no status logic beyond passing values through).
- Catch generic exceptions to format errors (the error middleware does it).

**Rule of thumb:** a controller action fits on one screen (≈ 5–25 lines).

### View / Routes (`routes/` or `views/`)
**Does:**
- Declare every endpoint: path, method, middlewares (auth guards), controller action.
- Group endpoints by resource (blueprints in Flask, routers in Express).

**Does not:**
- Contain logic other than wiring. No inline handlers with logic.

### Middlewares (`middlewares/`)
- Global error handler (mandatory): maps domain errors to status codes, hides internals on 500, logs.
- Auth guards (`require_admin`, `requireAdmin`).

### Config (`config/`)
- One module, reads `os.environ` / `process.env`, provides safe development defaults, never real secrets as defaults (playbook T-02).
- Plus a `.env.example` at the project root documenting every variable.

### Entry point
- Clear and single: anyone reading it understands how the app is assembled.
- Python/Flask: an application factory `create_app()` plus the `if __name__ == "__main__"` runner.
- Node/Express: build the app in a function, listen only when run directly (`require.main === module`), export the app for tests.

## Folder layout by stack

**Keep the original start command working** (`python app.py`, `npm start`). The baseline and the users of the project depend on it.

### Python / Flask

Packages live at the project root so `python app.py` keeps working without path hacks:

```
<project>/
├── app.py                         # entry point: create_app() + runner
├── config/
│   ├── __init__.py
│   └── settings.py
├── database/
│   ├── __init__.py
│   └── connection.py              # get_db/close_db or SQLAlchemy instance, schema, seed
├── models/
│   ├── __init__.py
│   ├── product_model.py
│   └── order_model.py
├── services/                      # only if there are integrations/side effects
│   └── notification_service.py
├── controllers/
│   ├── __init__.py
│   ├── product_controller.py
│   └── order_controller.py
├── routes/                        # Views layer (Flask blueprints)
│   ├── __init__.py
│   └── product_routes.py
├── middlewares/
│   ├── __init__.py
│   ├── error_handler.py
│   └── auth.py
├── requirements.txt
└── .env.example
```

```python
# app.py
from flask import Flask
from config.settings import Settings
from database import connection
from middlewares.error_handler import register_error_handlers
from routes import register_routes

def create_app(settings=Settings):
    app = Flask(__name__)
    app.config.from_object(settings)
    connection.init_app(app)
    register_error_handlers(app)
    register_routes(app)
    return app

app = create_app()

if __name__ == "__main__":
    app.run(host=Settings.HOST, port=Settings.PORT, debug=Settings.DEBUG)
```

```python
# routes/product_routes.py  (View)
from flask import Blueprint
from controllers import product_controller as c

bp = Blueprint("products", __name__)
bp.get("/produtos")(c.list_products)
bp.get("/produtos/<int:product_id>")(c.get_product)
bp.post("/produtos")(c.create_product)
```

```python
# controllers/product_controller.py  (Controller)
from flask import jsonify, request
from models import product_model

def get_product(product_id):
    product = product_model.get_by_id(product_id)          # raises NotFoundError if missing
    return jsonify({"dados": product, "sucesso": True}), 200
```

### Node.js / Express

```
<project>/
├── src/
│   ├── app.js                     # entry point / composition root
│   ├── config/index.js
│   ├── database/
│   │   ├── connection.js          # creates DB, schema, seed
│   │   └── query.js               # promise helpers (get/all/run/inTransaction)
│   ├── models/
│   │   ├── userModel.js
│   │   └── courseModel.js
│   ├── services/
│   │   └── paymentService.js
│   ├── controllers/
│   │   └── checkoutController.js
│   ├── routes/
│   │   └── index.js               # Views layer (express.Router)
│   └── middlewares/
│       ├── errorHandler.js
│       └── auth.js
├── package.json                   # "start" still points to src/app.js
└── .env.example
```

```js
// src/app.js
const express = require("express");
const config = require("./config");
const { createDatabase } = require("./database/connection");
const { buildRouter } = require("./routes");
const { errorHandler } = require("./middlewares/errorHandler");

async function createApp() {
  const db = await createDatabase();
  const app = express();
  app.use(express.json());
  app.use(buildRouter({ db, config }));   // routes build controllers/models with the injected db
  app.use(errorHandler);                   // last
  return app;
}

if (require.main === module) {
  createApp().then((app) => app.listen(config.port, () => console.log(`Listening on ${config.port}`)));
}

module.exports = { createApp };
```

### Other stacks

Keep the same four roles and dependency rule, using the ecosystem's conventions (e.g. Django apps already separate models/views; Spring uses `@Controller`/`@Service`/`@Repository`; Laravel ships MVC folders). Map existing folders to roles instead of inventing parallel ones.

## Adapting to the starting point

Phase 1 classifies the current architecture; the plan depends on it.

| Starting point | Signals | Plan |
|---|---|---|
| **Monolith** | 1–5 files, routing + SQL + rules mixed, God class/module | Create the full layout above; move code layer by layer (playbook T-06). |
| **Partially layered** | Folders like `models/`, `routes/`, `services/`, `utils/` exist | **Keep what is right**, fix what is wrong: extract fat route handlers into `controllers/`; move rules into models; wire or delete unused services/helpers; centralize errors and config. Do not rename folders that already play the right role (an existing `routes/` *is* the Views layer). |
| **Already MVC** | Thin controllers, models own data and rules | Only fix findings in place (security, N+1, validation, deprecated APIs). Do not restructure. |

Rules for partially layered projects:
- `utils/` keeps only generic, domain-free helpers (date parsing, formatting). Domain constants and validators move to `models/`.
- A `services/` folder must be used by something after the refactor; otherwise delete it.
- Do not duplicate: if the model has `is_overdue()`, controllers call it — they do not reimplement it.

## Naming conventions

| | Python | JavaScript |
|---|---|---|
| Files | `snake_case.py` (`order_model.py`) | `camelCase.js` (`orderModel.js`) |
| Classes | `PascalCase` | `PascalCase` |
| Functions/vars | `snake_case` | `camelCase` |
| Constants | `UPPER_SNAKE_CASE` | `UPPER_SNAKE_CASE` |

Code identifiers may be in the project's language (Portuguese names are fine if the project uses them); be consistent within the project. Public API field names never change.

## Definition of done (Phase 3)

- [ ] Folder structure follows the layout for the stack (or the adapted plan for partially layered projects).
- [ ] Config extracted to a config module; no secrets or debug flags hardcoded; `.env.example` present.
- [ ] Models abstract all data access; no SQL/ORM outside models (and the database module).
- [ ] Routes/Views only wire endpoints to controllers.
- [ ] Controllers concentrate the request flow and contain no SQL and no business rules.
- [ ] Error handling centralized in a middleware/handler; no per-handler generic `try/except`.
- [ ] One clear entry point; the original start command still works.
- [ ] Application boots without errors.
- [ ] Every baseline endpoint responds as before (or as an intentional, documented security change).
