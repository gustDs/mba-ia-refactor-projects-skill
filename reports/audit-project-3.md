================================
ARCHITECTURE AUDIT REPORT
================================
Project: task-manager-api
Stack:   Python 3.14 + Flask 3.0.0 (SQLite `instance/tasks.db` via Flask-SQLAlchemy 3.1.1 / SQLAlchemy 2.1.10)
Files:   15 analyzed (4 `__init__.py` quase vazios) | ~1160 lines of code
Architecture: Partially layered — existem `models/`, `routes/`, `services/` e `utils/`, mas as rotas concentram queries e regras, o service nunca é usado e os helpers/métodos de model são reimplementados nas rotas
Date:    2026-12-09

## Summary
CRITICAL: 3 | HIGH: 3 | MEDIUM: 6 | LOW: 5

| Severity | Count | Findings |
|---|---|---|
| CRITICAL | 3 | F-01, F-02, F-03 |
| HIGH | 3 | F-04, F-05, F-06 |
| MEDIUM | 6 | F-07, F-08, F-09, F-10, F-11, F-12 |
| LOW | 5 | F-13, F-14, F-15, F-16, F-17 |

## Findings

### F-01 [CRITICAL] Hardcoded Secrets (AP-02)
File: app.py:13; services/notification_service.py:7-10
Evidence: Static analysis
Description: `SECRET_KEY = 'super-secret-key-123'` literal no entry point; o `NotificationService` traz host, usuário e senha SMTP (`email_password = 'senha123'`) no construtor. A URI do banco também é fixa (app.py:11).
Impact: A chave que assina sessões e a credencial do e-mail corporativo ficam no repositório; não há como configurar por ambiente.
Recommendation: `config/settings.py` lendo `os.environ` (sem defaults reais) e `.env.example`; credenciais SMTP via config injetada no service. (Playbook: T-02)

### F-02 [CRITICAL] Insecure Password Handling (AP-03)
File: models/user.py:27-32, 21; routes/user_routes.py:33, 85, 129, 209
Evidence: Runtime-confirmed — `GET /users/1` retornou `"password": "81dc9bdb52d04dc20036dbd8313ed055"` (MD5 de `"1234"`); `POST /users`, `PUT /users/<id>` e `POST /login` também devolvem o hash.
Description: Senhas com `hashlib.md5` sem salt e comparação direta; `User.to_dict()` inclui `password` e é usado nas respostas de detalhe, criação, atualização e login.
Impact: Hashes MD5 sem salt são revertidos por tabelas prontas em segundos; qualquer cliente obtém o hash de qualquer usuário.
Recommendation: `werkzeug.security.generate_password_hash`/`check_password_hash`, seed pela mesma função e `to_dict()` sem senha. (Playbook: T-03)

### F-03 [CRITICAL] Missing Authentication / Authorization (AP-04)
File: routes/user_routes.py:52, 71-78, 119-122, 134-151, 210; routes/task_routes.py:225-238; routes/report_routes.py:211-223
Evidence: Runtime-confirmed — `POST /users` público com `"role": "admin"` criou um administrador (201); o login devolve `"token": "fake-jwt-token-2"`, previsível e não verificado por nenhuma rota.
Description: Nenhuma rota exige identidade. O campo de privilégio `role` é aceito do corpo no cadastro público e na atualização; exclusões de usuários, tasks e categorias são anônimas; o token é `'fake-jwt-token-' + str(user.id)`.
Impact: Escalada de privilégio trivial (qualquer um vira admin), exclusão de contas por terceiros e token forjável.
Recommendation: Ignorar/recusar papéis privilegiados no cadastro público e exigir autorização admin (`X-Admin-Token`) para atribuir papel e excluir usuários; token imprevisível (`secrets.token_urlsafe`) com verificação real registrada como follow-up. (Playbook: T-04)

### F-04 [HIGH] Debug Mode Enabled for Production (AP-07)
File: app.py:34
Evidence: Runtime-confirmed — log de boot `Debugger is active!` em `0.0.0.0` (inclusive IP da rede local); `POST /tasks` com `"priority": "alta"` devolveu a página interativa do Werkzeug Debugger com traceback e código-fonte.
Description: `app.run(debug=True, host='0.0.0.0', port=5000)` fixo.
Impact: O console do debugger permite execução remota de código; tracebacks expõem o código.
Recommendation: `DEBUG`/`HOST`/`PORT` via config com default seguro (`DEBUG=false`, `127.0.0.1`). (Playbook: T-02)

### F-05 [HIGH] Misplaced Business Logic — Fat Routes (AP-08)
File: routes/task_routes.py:85-154, 156-223, 273-299; routes/user_routes.py:42-90, 92-132; routes/report_routes.py:12-101, 103-155, 157-223
Evidence: Static analysis
Description: As funções de rota validam entrada, consultam o ORM, aplicam regras (atraso, taxa de conclusão, papéis, faixas de prioridade), persistem e formatam a resposta — handlers de 50–90 linhas. Os models são anêmicos. O CRUD de categorias está em `report_routes.py`, fora do recurso.
Impact: Regras impossíveis de testar sem HTTP e divergentes entre rotas (ver F-10); arquivo de rotas com responsabilidades misturadas.
Recommendation: Criar `controllers/` (fluxo da requisição), mover regras e validação para os models, `routes/` só com o wiring, categorias em `routes/category_routes.py`. (Playbook: T-07, T-06)

### F-06 [HIGH] Layer Bypass / Unused Layers (AP-09)
File: routes/task_routes.py:14, 42, 51, 147-148; routes/user_routes.py:12, 35, 81-82; routes/report_routes.py:15-30, 159-163; services/notification_service.py:1-48; utils/helpers.py:57-108
Evidence: Static analysis — `NotificationService`, `process_task_data`, `validate_email`, `is_valid_color`, `parse_date` e as constantes de `utils/helpers.py` têm 0 chamadas no projeto.
Description: Rotas acessam `Model.query`/`db.session` diretamente; a pasta `services/` existe mas nunca é importada (e o service cria a própria conexão SMTP, `smtplib.SMTP(...)` em notification_service.py:15); `utils/helpers.py` tem um validador completo de tasks que ninguém usa.
Impact: Camadas que existem só no nome; manutenção dobrada e código morto que parece ativo.
Recommendation: Dados via models, rotas → controllers → models; remover o service e os helpers sem uso (ou ligá-los, se houver necessidade real). (Playbook: T-06)

### F-07 [MEDIUM] N+1 Queries (AP-13)
File: routes/task_routes.py:41-57; routes/user_routes.py:22; routes/report_routes.py:15-28, 55-61, 161-163; routes/task_routes.py:275-281
Evidence: Static analysis
Description: `GET /tasks` faz 2 queries por task (usuário e categoria); `GET /users` dispara lazy load de `u.tasks` por usuário; `/reports/summary` faz 12 `COUNT` separados + 1 query de tasks por usuário; `/categories` faz 1 `COUNT` por categoria; `/tasks/stats` faz 5 `COUNT` + carga completa.
Impact: Número de queries cresce linearmente com tasks/usuários/categorias.
Recommendation: `joinedload` para usuário/categoria, `GROUP BY` para contagens. (Playbook: T-10)

### F-08 [MEDIUM] Missing or Inconsistent Input Validation (AP-14)
File: routes/task_routes.py:113, 182, 166-170, 261, 264; routes/user_routes.py:102-103, 124-125; routes/report_routes.py:180, 196-202
Evidence: Runtime-confirmed — `POST /tasks` com `"priority": "alta"` → 500 (`TypeError: '<' not supported between 'str' and 'int'`); `GET /tasks/search?priority=abc` → 500 (`ValueError: invalid literal for int()`).
Description: Prioridade comparada sem checar tipo; `int()` em query params sem tratamento; título no update sem checagem de tipo; `name` e `active` do usuário sem validação; cor da categoria aceita qualquer valor (o validador `is_valid_color` existe e não é usado); `update_category` não checa corpo vazio.
Impact: Entradas inválidas viram 500 com traceback; dados inconsistentes persistidos.
Recommendation: Validadores únicos no model, usados por create e update, retornando 400. (Playbook: T-11)

### F-09 [MEDIUM] Scattered or Swallowed Error Handling (AP-15)
File: routes/task_routes.py:62, 137, 151, 204, 221, 236; routes/user_routes.py:87, 130, 149; routes/report_routes.py:186, 207, 221; utils/helpers.py:46, 49, 88
Evidence: Runtime-confirmed — exceções não tratadas (F-08) devolvem HTML do debugger em vez de JSON.
Description: `except:` nu em 12 pontos (captura até `KeyboardInterrupt`/`SystemExit`); `GET /tasks` engole qualquer erro; não há `@app.errorhandler`; erros não previstos escapam como HTML.
Impact: Falhas silenciosas e contrato de erro imprevisível.
Recommendation: Exceções de domínio + handler global em `middlewares/error_handler.py` com `{"error": ...}` e mensagem genérica no 500. (Playbook: T-12)

### F-10 [MEDIUM] Duplicated Logic / Ignored Abstractions (AP-16)
File: routes/task_routes.py:16-28, 30-39, 71-80, 110, 177, 283-287; routes/user_routes.py:61, 106, 171-180; routes/report_routes.py:33-37, 132-135; models/task.py:38-60; utils/helpers.py:19-23, 57-108
Evidence: Static analysis — `Task.is_overdue`, `validate_status`, `validate_priority` e `helpers.validate_email` têm 0 chamadas.
Description: A regra de atraso está copiada em 6 lugares enquanto `Task.is_overdue()` existe sem uso; a serialização de task é refeita em `GET /tasks` em vez de `to_dict()`; lista de status repetida 4 vezes; regex de e-mail repetido 2 vezes com helper equivalente sem uso.
Impact: Mudar uma regra exige editar vários arquivos; alto risco de divergência.
Recommendation: Uma fonte de verdade por regra no model (`is_overdue`, `to_dict(include_overdue=True)`, constantes), chamada pelos controllers. (Playbook: T-13)

### F-11 [MEDIUM] Deprecated APIs and Obsolete Dependencies (AP-17)
File: models/category.py:11; models/task.py:15, 16, 52; models/user.py:14; routes/task_routes.py:31, 42, 51, 67, 72, 117, 122, 158, 188, 195, 215, 227, 285; routes/user_routes.py:29, 94, 136, 155, 172; routes/report_routes.py:35, 42, 45, 71, 105, 133, 192, 213; services/notification_service.py:35; utils/helpers.py:38; seed.py:66-74; requirements.txt:1-6
Evidence: Runtime-confirmed — `python -W default`: `DeprecationWarning: datetime.datetime.utcnow() is deprecated` e `LegacyAPIWarning: The Query.get() method is considered legacy` nas linhas listadas. `pip-audit`: 22 advisories em 5 pacotes — flask 3.0.0 (fix 3.1.3), flask-cors 4.0.0 (6 advisories, fix 6.0.0), marshmallow 3.20.1, requests 2.31.0, python-dotenv 1.0.0.
Description: `datetime.utcnow()` (depreciado no Python ≥ 3.12) em models, rotas, service, helpers e seed; `Model.query.get()` legado no SQLAlchemy 2.x; dependências fixadas em versões vulneráveis.
Impact: Quebra quando a API for removida; exposição a CVEs públicos.
Recommendation: helper `utcnow()` com `datetime.now(timezone.utc).replace(tzinfo=None)`, `db.session.get(Model, id)`, flask 3.1.3 e flask-cors 6.0.0; remover os pacotes sem uso (F-15). (Playbook: T-14)

### F-12 [MEDIUM] Deep Nesting (AP-19)
File: routes/task_routes.py:30-57, 71-80; routes/user_routes.py:171-180; routes/report_routes.py:33-37, 132-135; models/task.py:50-60; utils/helpers.py:60-69
Evidence: Static analysis
Description: Pirâmides de `if/else` de 3–4 níveis para regras simples (atraso, nome do usuário/categoria).
Impact: Fluxo difícil de ler; contribui para as cópias divergentes de F-10.
Recommendation: Guard clauses e uma expressão booleana no model. (Playbook: T-13, T-17)

### F-13 [LOW] Magic Numbers and Hardcoded Enumerations (AP-20)
File: routes/task_routes.py:96, 99, 104, 110, 113, 177, 182; routes/user_routes.py:52, 64, 71, 115, 120; routes/report_routes.py:45, 129, 180; utils/helpers.py:110-116
Evidence: Static analysis
Description: Limites de título (3/200), prioridade (1–5, padrão 3, "alta" ≤ 2), senha mínima (4), janela de 7 dias, cor padrão e listas de status/papéis inline — enquanto `utils/helpers.py` define constantes equivalentes que ninguém usa.
Impact: Regras escondidas em literais e constantes mortas.
Recommendation: Constantes nomeadas no model, usadas por todos. (Playbook: T-17)

### F-14 [LOW] Poor Naming (AP-21)
File: models/category.py:14; models/task.py:45; models/user.py:27, 31; routes/task_routes.py:16, 51, 268; routes/user_routes.py:13; routes/report_routes.py:55, 161, 192; seed.py:78
Evidence: Static analysis
Description: `d`, `p`, `pwd`, `t`, `u`, `c`, `cat`, `td` para valores de domínio.
Impact: Leitura mais lenta.
Recommendation: Nomes descritivos internos (contrato HTTP mantido). (Playbook: T-17)

### F-15 [LOW] Unused Imports and Dependencies (AP-22)
File: app.py:7; models/task.py:3; routes/task_routes.py:7; routes/user_routes.py:6; routes/report_routes.py:7-8; utils/helpers.py:3-7; requirements.txt:4-6
Evidence: Static analysis — `pyflakes` lista 20 imports sem uso; `marshmallow`, `requests` e `python-dotenv` não são importados em nenhum arquivo.
Description: `os`, `sys`, `json`, `time`, `math`, `hashlib`, `format_date`, `calculate_percentage` importados sem uso; 3 pacotes declarados e nunca usados (dois com advisories).
Impact: Ruído e superfície de ataque desnecessária.
Recommendation: Remover imports e pacotes. (Playbook: T-17, T-14)

### F-16 [LOW] Print as Logging (AP-23)
File: routes/task_routes.py:149, 153, 219, 234; routes/user_routes.py:83, 89, 147; services/notification_service.py:21, 24; utils/helpers.py:39-41
Evidence: Static analysis
Description: `print` para eventos e erros.
Impact: Sem níveis nem destino configurável.
Recommendation: `logging`. (Playbook: T-17)

### F-17 [LOW] Non-idiomatic / Verbose Code (AP-24)
File: models/task.py:40-43, 46-48; models/user.py:35-38; utils/helpers.py:21-23, 53-55, 103; routes/task_routes.py:141, 210, 287; routes/report_routes.py:37, 61
Evidence: Static analysis
Description: `if cond: return True else: return False`; `type(x) == list`; `x = x + 1` em contadores.
Impact: Código mais longo sem ganho.
Recommendation: Retornar a expressão, `isinstance`, `+=`/`sum`. (Playbook: T-17)

## Deprecated APIs
| Location | Deprecated usage | Modern equivalent |
|---|---|---|
| models/*.py, routes/*.py, services/notification_service.py:35, utils/helpers.py:38, seed.py:66-74 | `datetime.utcnow()` (Python ≥ 3.12) | `datetime.now(timezone.utc).replace(tzinfo=None)` |
| routes/task_routes.py:42, 51, 67, 117, 122, 158, 188, 195, 227; routes/user_routes.py:29, 94, 136, 155; routes/report_routes.py:105, 192, 213 | `Model.query.get(id)` (legado no SQLAlchemy 2.x) | `db.session.get(Model, id)` |
| requirements.txt:1 | flask==3.0.0 (PYSEC-2026-2151) | flask==3.1.3 |
| requirements.txt:3 | flask-cors==4.0.0 (PYSEC-2024-71, PYSEC-2024-271, PYSEC-2026-1383/1384/1385) | flask-cors==6.0.0 |
| requirements.txt:4-6 | marshmallow 3.20.1, requests 2.31.0, python-dotenv 1.0.0 (com advisories) | remover — não são usados |

## Checked and discarded (optional)
- AP-01 SQL Injection — todo acesso via ORM; `Task.title.like(f'%{query}%')` em routes/task_routes.py:252-253 é bound parameter (caso "Not a finding").
- AP-05 — a exposição relevante (hash de senha) está em F-02; nenhuma rota devolve `SECRET_KEY` ou logs com dados sensíveis.
- AP-06 God Class — rotas já separadas por recurso; o problema é de fat routes (F-05).
- AP-10 — `db = SQLAlchemy()` é singleton gerenciado pelo framework; a lista `notifications` do service fica em instância nunca criada.
- AP-12 — `DELETE /categories/4` com tasks vinculadas: o ORM anulou `category_id` (verificado em `GET /tasks/4`); o delete de usuário remove as tasks na mesma transação.
- AP-18 — não há efeitos colaterais inline nos handlers; o service de notificação existe mas não é usado (F-06).
- `CORS(app)` liberado (app.py:15) — API sem cookies/credenciais; risco coberto por F-03.

## Refactoring plan (Phase 3 preview)
Target: Partially layered → manter `models/`, `routes/` (camada View, blueprints) e nomes existentes; adicionar `config/settings.py`, `controllers/` (task, user, report, category), `middlewares/` (error_handler, auth); mover regras/validação/constantes para `models/`; categorias em `routes/category_routes.py`; remover `services/` e `utils/helpers.py` sem uso.
Planned transformations: T-02 (F-01, F-04), T-03 (F-02), T-04 (F-03), T-06 (F-05, F-06), T-07 (F-05), T-10 (F-07), T-11 (F-08), T-12 (F-09), T-13 (F-10, F-12), T-14 (F-11, F-15), T-17 (F-13, F-14, F-15, F-16, F-17)
Intentional contract changes (security):
- `password` removido das respostas de `GET /users/<id>`, `POST /users`, `PUT /users/<id>` e `POST /login`.
- `POST /users` com `role` `admin`/`manager` e `PUT /users/<id>` alterando `role` — exigem `X-Admin-Token` (403 sem ele); `role` inválido continua 400.
- `DELETE /users/<id>` — exige `X-Admin-Token` (403 sem ele).
- `POST /login` — `token` passa a ser aleatório (`secrets.token_urlsafe`), mesmo campo.
- Entradas inválidas que hoje dão 500 (prioridade não numérica, filtros de busca inválidos) passam a 400; 500 passa a JSON genérico, sem debugger.
- Bind padrão `127.0.0.1` e debug desligado (configuráveis por ambiente).
Out of scope / recommended follow-ups: autenticação real (JWT/sessão verificada em todas as rotas de escrita); notificações por e-mail (o service removido pode voltar quando houver um gatilho real, com SMTP via config); paginação; migrações de schema.

================================
Total: 17 findings
================================
