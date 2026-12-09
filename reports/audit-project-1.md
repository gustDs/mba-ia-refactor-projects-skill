================================
ARCHITECTURE AUDIT REPORT
================================
Project: code-smells-project
Stack:   Python 3.14 + Flask 3.1.1 (SQLite `loja.db`, raw SQL via sqlite3)
Files:   4 analyzed | ~780 lines of code
Architecture: Monolith — roteamento, SQL, regras de negócio e serialização misturados em 4 arquivos planos, sem camadas
Date:    2026-12-09

## Summary
CRITICAL: 6 | HIGH: 6 | MEDIUM: 6 | LOW: 5

| Severity | Count | Findings |
|---|---|---|
| CRITICAL | 6 | F-01, F-02, F-03, F-04, F-05, F-06 |
| HIGH | 6 | F-07, F-08, F-09, F-10, F-11, F-12 |
| MEDIUM | 6 | F-13, F-14, F-15, F-16, F-17, F-18 |
| LOW | 5 | F-19, F-20, F-21, F-22, F-23 |

## Findings

### F-01 [CRITICAL] SQL Injection (AP-01)
File: models.py:28, 47-50, 57-61, 68, 92, 109-111, 126-129, 140, 149-151, 155, 157-161, 163-166, 174, 188, 192, 220, 224, 279-281, 289-299; app.py:59-78
Evidence: Runtime-confirmed — `POST /login` com email `admin@loja.com' --` e senha qualquer retornou 200 autenticado como Admin; `GET /produtos/busca?q=' OR 1=1 --` retornou 500 (`incomplete input`); `POST /produtos` com nome `Livro D'Avila` retornou 500 (`near "Avila": syntax error`).
Description: Todas as queries da camada de dados são montadas por concatenação de strings com valores da requisição (ex.: `"SELECT * FROM usuarios WHERE email = '" + email + "' AND senha = '" + senha + "'"` em models.py:110; filtros de busca com `query += " AND categoria = '" + categoria + "'"` em models.py:293). Além disso, `POST /admin/query` (app.py:59-78) executa qualquer SQL enviado no corpo.
Impact: Bypass de autenticação, leitura de qualquer tabela (incluindo senhas), alteração e destruição arbitrária de dados; nomes legítimos com apóstrofo quebram o cadastro.
Recommendation: Usar placeholders `?` com tupla de parâmetros em todas as queries; remover a execução de SQL vindo do cliente. (Playbook: T-01, T-04)

### F-02 [CRITICAL] Hardcoded Secrets (AP-02)
File: app.py:7; controllers.py:289
Evidence: Static analysis (exposição em runtime coberta por F-05)
Description: `app.config["SECRET_KEY"] = "minha-chave-super-secreta-123"` definido como literal no código e repetido como literal em `health_check`.
Impact: Qualquer pessoa com acesso ao repositório conhece a chave usada para assinar sessões/cookies do Flask; não é possível rotacionar sem deploy de código.
Recommendation: Ler `SECRET_KEY` (e demais configs) de variáveis de ambiente em `config/settings.py`, com `.env.example` documentando-as. (Playbook: T-02)

### F-03 [CRITICAL] Insecure Password Handling (AP-03)
File: models.py:126-129, 109-111, 83, 99; database.py:75-83
Evidence: Runtime-confirmed — `GET /usuarios` e `GET /usuarios/1` retornaram o campo `"senha": "admin123"` em texto puro.
Description: Senhas são gravadas em texto puro (`criar_usuario` e seed), comparadas diretamente no `WHERE senha = '...'` e incluídas nos dicionários serializados de usuário (`"senha": row["senha"]`) devolvidos pela API.
Impact: Vazamento de todas as credenciais por um simples GET; qualquer leitura do banco (ou SQL injection, F-01) expõe as senhas reais dos usuários.
Recommendation: Gerar hash com `werkzeug.security.generate_password_hash`, verificar com `check_password_hash`, migrar o seed e remover `senha` de todas as respostas. (Playbook: T-03)

### F-04 [CRITICAL] Missing Authentication / Authorization (AP-04)
File: app.py:47-57, 59-78; app.py:15-16, 18-19, 24, 26, 28; controllers.py:167-186
Evidence: Runtime-confirmed — `POST /admin/query` sem credenciais executou `SELECT` e retornou dados; `POST /admin/reset-db` sem credenciais apagou todas as tabelas (`/health` passou a mostrar contagens 0).
Description: Não existe nenhum mecanismo de autenticação: `/admin/reset-db` e `/admin/query` são públicos; `PUT/DELETE /produtos/<id>`, `PUT /pedidos/<id>/status`, `GET /usuarios`, `GET /pedidos` e `GET /relatorios/vendas` também. O `/login` apenas devolve os dados do usuário, sem emitir token/sessão verificado por outra rota.
Impact: Qualquer cliente anônimo pode apagar o banco, executar SQL arbitrário, alterar preços/estoque, mudar status de pedidos e ler dados de todos os usuários e o faturamento.
Recommendation: Proteger rotas administrativas com decorator `require_admin` (token via config/env), remover a capacidade de executar SQL do cliente (rota responde 403). (Playbook: T-04)

### F-05 [CRITICAL] Sensitive Data Exposure (AP-05)
File: controllers.py:285-289; controllers.py:161, 179, 182
Evidence: Runtime-confirmed — `GET /health` retornou `"secret_key": "minha-chave-super-secreta-123"`, `"db_path": "loja.db"` e `"debug": true`.
Description: O health check público devolve a chave secreta, o caminho do banco e a flag de debug; os logs gravam o e-mail de cada cadastro/tentativa de login. (Mensagens de erro internas devolvidas ao cliente estão em F-15.)
Impact: Qualquer pessoa obtém a `SECRET_KEY` (forja de sessões) e detalhes de infraestrutura; e-mails de usuários ficam nos logs.
Recommendation: Manter no `/health` apenas `status`, `database`, `counts`, `versao`, `ambiente`; não logar dados pessoais. (Playbook: T-05)

### F-06 [CRITICAL] God Class / God Module (AP-06)
File: models.py:1-314; app.py:1-88
Evidence: Static analysis
Description: `models.py` concentra acesso a dados, serialização e regras de negócio (cálculo de total, verificação de estoque, faixas de desconto) de 4 domínios distintos (produtos, usuários, pedidos, relatórios). `app.py` mistura configuração, registro de rotas e endpoints com SQL inline.
Impact: Impossível testar regras isoladamente; qualquer mudança em um domínio arrisca os demais; sem fronteiras claras para evoluir o código.
Recommendation: Separar em `config/`, `database/`, `models/` por domínio, `controllers/`, `routes/` (blueprints) e `middlewares/`. (Playbook: T-06)

### F-07 [HIGH] Debug Mode Enabled for Production (AP-07)
File: app.py:8, 88; controllers.py:288
Evidence: Runtime-confirmed — log de boot: `Debug mode: on`, `Debugger is active!`, `Running on all addresses (0.0.0.0)` (inclusive no IP da rede local).
Description: `DEBUG = True` e `app.run(host="0.0.0.0", debug=True)` fixos no código.
Impact: O debugger do Werkzeug exposto na rede permite execução remota de código; tracebacks vazam detalhes internos.
Recommendation: Controlar `DEBUG`/`HOST`/`PORT` por variáveis de ambiente com default seguro (`DEBUG=false`). (Playbook: T-02)

### F-08 [HIGH] Misplaced Business Logic (AP-08)
File: controllers.py:24-62, 64-96, 237-255; models.py:133-169, 235-273
Evidence: Static analysis
Description: Regras de domínio de produto (nome 2–200 caracteres, preço/estoque não negativos, categorias válidas) e transições de status de pedido estão nos controllers; a função de acesso a dados `criar_pedido` calcula total, valida estoque e decide o resultado; `relatorio_vendas` aplica faixas de desconto dentro da query layer.
Impact: Regras duplicadas e espalhadas, impossíveis de testar sem HTTP/banco; risco de divergência (ver F-14).
Recommendation: Mover validações e regras para os models de cada domínio; controllers apenas leem a requisição, chamam o model e formatam a resposta. (Playbook: T-07)

### F-09 [HIGH] Layer Bypass (AP-09)
File: app.py:47-57, 59-78; controllers.py:264-274
Evidence: Static analysis
Description: O entry point acessa o banco diretamente (`get_db()` + `cursor.execute`) nas rotas admin, e `health_check` no controller executa SQL próprio em vez de usar o model.
Impact: SQL espalhado fora da camada de dados; mudanças de schema exigem caçar queries em vários arquivos.
Recommendation: Toda consulta passa por funções do model; rotas/controllers não importam `get_db`. (Playbook: T-06)

### F-10 [HIGH] Global Mutable State (AP-10)
File: database.py:4, 7-10
Evidence: Static analysis
Description: Uma única conexão SQLite global (`db_connection = None` + `global db_connection`) aberta com `check_same_thread=False` e compartilhada por todas as requisições/threads do servidor.
Impact: Condições de corrida entre requisições concorrentes; transações de uma requisição podem ser confirmadas/afetadas por outra (ver F-12); conexão nunca é fechada.
Recommendation: Conexão por requisição em `flask.g` com `teardown_appcontext` fechando-a. (Playbook: T-08)

### F-11 [HIGH] Tight Coupling (AP-11)
File: models.py:1; controllers.py:3; app.py:4; database.py:10
Evidence: Static analysis
Description: Todas as camadas importam a função concreta `get_db` do módulo `database` e cada função abre/obtém a conexão por conta própria, com caminho do banco fixo (`db_path = "loja.db"`).
Impact: Não há como apontar para outro banco (teste, homologação) sem patch de módulo; testes isolados ficam inviáveis.
Recommendation: Conexão gerenciada pela app factory (config `DATABASE_PATH`) e obtida via contexto da aplicação. (Playbook: T-08)

### F-12 [HIGH] Data Integrity Risks (AP-12)
File: models.py:133-169, 65-70; controllers.py:245-250
Evidence: Runtime-confirmed (parcial) — `PUT /pedidos/999/status` (pedido inexistente) retornou 200 `Status atualizado`.
Description: `criar_pedido` verifica estoque em uma query e decrementa em outra (`UPDATE produtos SET estoque = estoque - n` sem `WHERE estoque >= n`), com vários `INSERT/UPDATE` sem transação explícita nem rollback — numa conexão compartilhada (F-10), uma falha no meio deixa escritas pendentes que o próximo `commit` de outra requisição confirma. `deletar_produto` remove fisicamente produtos referenciados em `itens_pedido` (órfãos — o código já trata com `"Desconhecido"`), ignorando a coluna `ativo`. O cancelamento promete "Devolver estoque" mas não devolve. Atualização de status não verifica se o pedido existe.
Impact: Estoque negativo sob concorrência, pedidos parcialmente gravados, histórico de pedidos com produtos perdidos e estoque nunca restaurado em cancelamentos.
Recommendation: Envolver a criação do pedido em transação (`with conn:`), decremento condicional, 404 para pedido inexistente; registrar como follow-up a política de exclusão/restock (mudança de comportamento). (Playbook: T-09)

### F-13 [MEDIUM] N+1 Queries (AP-13)
File: models.py:177-199, 209-231, 154-156, 239-254; controllers.py:268-274
Evidence: Static analysis
Description: Listagem de pedidos faz 1 query por pedido para itens e 1 query por item para o nome do produto; `criar_pedido` re-busca o preço de cada produto já lido; relatório e health check fazem várias `COUNT(*)` separadas que um único `GROUP BY`/subquery resolveria.
Impact: Número de queries cresce com pedidos × itens; `GET /pedidos` degrada linearmente com o volume.
Recommendation: Um `JOIN itens_pedido/produtos` agrupado em Python; relatório com agregação condicional em uma query. (Playbook: T-10)

### F-14 [MEDIUM] Missing or Inconsistent Input Validation (AP-14)
File: controllers.py:43-50, 64-90, 118-121, 169-170, 188-201, 239-240
Evidence: Runtime-confirmed — `POST /produtos` com `preco: "abc"` → 500 (`'<' not supported...`); `GET /produtos/busca?preco_min=abc` → 500 (`could not convert string to float`); `POST /login` sem corpo JSON → 500 (`415 Unsupported Media Type`).
Description: Comparações numéricas sobre valores crus da requisição, `float()` sem tratamento, `get_json()` usado sem checar `None`; o update de produto não valida tamanho do nome nem categoria (o create valida); itens de pedido não têm `quantidade` validada (quantidade negativa passa e aumenta o estoque).
Impact: Entradas inválidas viram 500 em vez de 400; dados inconsistentes persistidos via update e pedidos com quantidade negativa.
Recommendation: Validadores únicos por domínio no model, usados por create e update, retornando 400. (Playbook: T-11)

### F-15 [MEDIUM] Scattered or Swallowed Error Handling (AP-15)
File: controllers.py:10-12, 21-22, 60-62, 95-96, 108-109, 125-126, 133-134, 143-144, 164-165, 185-186, 218-220, 226-227, 234-235, 254-255, 261-262, 291-292; app.py:77-78
Evidence: Runtime-confirmed — respostas 500 ecoaram mensagens internas do SQLite e do Werkzeug (`near "Avila": syntax error`, `415 Unsupported Media Type: ...`).
Description: Cada handler repete `try/except Exception` devolvendo `str(e)`; não há `@app.errorhandler`; formatos de erro inconsistentes (`{"erro"}`, `{"erro","sucesso":false}`, `{"status":"erro","detalhes"}`).
Impact: Vazamento de detalhes internos, código repetido em 17 pontos e contrato de erro imprevisível para clientes.
Recommendation: Exceções de domínio + handler global em `middlewares/error_handler.py` com resposta JSON padronizada e mensagem genérica para 500. (Playbook: T-12)

### F-16 [MEDIUM] Duplicated Logic (AP-16)
File: models.py:12-21, 31-40, 304-313, 79-86, 95-102, 171-201, 203-233; controllers.py:28-46, 72-90
Evidence: Static analysis
Description: Mapeamento linha→dict de produto repetido 3 vezes e de usuário 2 vezes; `get_pedidos_usuario` e `get_todos_pedidos` são idênticas exceto pelo `WHERE`; validação de produto copiada entre create e update.
Impact: Correções precisam ser replicadas em vários pontos (ex.: remover `senha` exige editar 2 lugares); alto risco de divergência.
Recommendation: Funções únicas de serialização por entidade e uma consulta de pedidos parametrizada por filtro opcional. (Playbook: T-13)

### F-17 [MEDIUM] Deprecated APIs and Obsolete Dependencies (AP-17)
File: requirements.txt:1, 2
Evidence: Runtime-confirmed — `pip-audit -r requirements.txt`: flask 3.1.1 com 1 advisory (PYSEC-2026-2151, corrigido em 3.1.3); flask-cors 5.0.1 com 3 advisories (PYSEC-2026-1383, -1384, -1385, corrigidos em 6.0.0). Nenhum `DeprecationWarning` em runtime (`python -W default app.py`) e nenhuma API da tabela de depreciação encontrada no código.
Description: Dependências fixadas em versões com vulnerabilidades conhecidas.
Impact: Exposição a CVEs públicos do framework e do middleware de CORS.
Recommendation: Atualizar para `flask==3.1.3` (patch) e `flask-cors==6.0.0` (major — validar comportamento de CORS). (Playbook: T-14)

### F-18 [MEDIUM] Side Effects Inline in Request Handlers (AP-18)
File: controllers.py:208-210, 247-250
Evidence: Static analysis
Description: "Envio" de e-mail, SMS e push e notificações de aprovação/cancelamento simulados com `print` diretamente no fluxo do controller.
Impact: Integrações reais ficariam acopladas ao HTTP (latência e falhas externas derrubando a requisição); não há ponto único para trocar/mocar notificações.
Recommendation: Extrair para `services/notification_service.py` chamado pelo controller. (Playbook: T-16)

### F-19 [LOW] Magic Numbers and Hardcoded Enumerations (AP-20)
File: controllers.py:47, 49, 52, 242; models.py:257-262; app.py:36; controllers.py:285
Evidence: Static analysis
Description: Limites de nome (2/200), lista de categorias e de status inline nos handlers, faixas de desconto (10000/5000/1000 → 10%/5%/2%) e versão `"1.0.0"` repetida.
Impact: Regras de negócio escondidas em literais; mudar uma regra exige procurar ocorrências.
Recommendation: Constantes nomeadas em `models/constants.py`. (Playbook: T-17)

### F-20 [LOW] Poor Naming (AP-21)
File: controllers.py:14, 56, 64, 98, 136, 160; models.py:24, 54, 65, 89, 187, 191, 219, 223
Evidence: Static analysis
Description: Variáveis/parâmetros `id` sombreando o builtin do Python; cursores `cursor2`/`cursor3` e `prod` sem significado de domínio.
Impact: Legibilidade reduzida e risco de bugs por sombreamento de builtin.
Recommendation: Renomear para `produto_id`, `usuario_id`, etc. (nomes internos; contrato HTTP mantido). (Playbook: T-17)

### F-21 [LOW] Unused Imports and Dependencies (AP-22)
File: models.py:2; database.py:2
Evidence: Static analysis
Description: `import sqlite3` em models.py e `import os` em database.py nunca são usados.
Impact: Ruído e falsa impressão de dependência.
Recommendation: Remover os imports. (Playbook: T-17)

### F-22 [LOW] Print/Console as Logging (AP-23)
File: controllers.py:8, 11, 57, 61, 106, 161, 179, 182, 208-210, 219, 248, 250; app.py:56, 83-86
Evidence: Static analysis
Description: Eventos operacionais e erros registrados com `print` e concatenação de strings.
Impact: Sem níveis, timestamps nem destino configurável; saída perdida quando stdout está bufferizado.
Recommendation: Usar `logging` (`app.logger`/`logging.getLogger(__name__)`) com níveis. (Playbook: T-17)

### F-23 [LOW] Non-idiomatic / Verbose Code (AP-24)
File: controllers.py:200; models.py:63, 70, 146, 283
Evidence: Static analysis
Description: `if not itens or len(itens) == 0` redundante; funções que sempre retornam `True` com retorno ignorado; `total = total + ...` em vez de `+=`/`sum()`.
Impact: Código mais longo e menos claro sem ganho.
Recommendation: Simplificar as expressões e remover retornos sem uso. (Playbook: T-17)

## Deprecated APIs
| Location | Deprecated usage | Modern equivalent |
|---|---|---|
| requirements.txt:1 | flask==3.1.1 (PYSEC-2026-2151) | flask==3.1.3 |
| requirements.txt:2 | flask-cors==5.0.1 (PYSEC-2026-1383, PYSEC-2026-1384, PYSEC-2026-1385) | flask-cors==6.0.0 |

Também verificado: tabela de APIs depreciadas do catálogo (nenhuma ocorrência no código) e warnings em runtime com `python -W default app.py` em Python 3.14.6 (nenhum).

## Checked and discarded (optional)
- `CORS(app)` liberado para qualquer origem em app.py:9 — API não usa cookies/credenciais; o risco real é a ausência de autenticação, já coberta por F-04.
- `SELECT * FROM pedidos` em models.py:206 e `COUNT(*) ... WHERE status = 'pendente'` em models.py:247-253 — SQL com literais constantes, sem entrada do usuário (caso "Not a finding" do AP-01).
- AP-19 (Callback Hell / Deep Nesting) — código síncrono, aninhamento máximo de 3 níveis; nada a reportar.

## Refactoring plan (Phase 3 preview)
Target: Monolith → layout Python/Flask completo de `mvc-guidelines.md`: `app.py` (create_app + runner) + `config/settings.py`, `database/connection.py`, `models/` (produto, usuario, pedido, relatorio), `services/notification_service.py`, `controllers/`, `routes/` (blueprints), `middlewares/` (error_handler, auth).
Planned transformations: T-01 (F-01), T-02 (F-02, F-07), T-03 (F-03), T-04 (F-04, F-01 /admin/query), T-05 (F-05), T-06 (F-06, F-09), T-07 (F-08), T-08 (F-10, F-11), T-09 (F-12), T-10 (F-13), T-11 (F-14), T-12 (F-15), T-13 (F-16), T-14 (F-17), T-16 (F-18), T-17 (F-19, F-20, F-21, F-22, F-23)
Intentional contract changes (security):
- `GET /usuarios`, `GET /usuarios/<id>` — campo `senha` removido das respostas.
- `GET /health` — campos `secret_key`, `db_path` e `debug` removidos.
- `POST /admin/reset-db` — exige header `X-Admin-Token` (401/403 sem ele).
- `POST /admin/query` — deixa de executar SQL do cliente (403).
- Entradas inválidas que hoje geram 500 passam a retornar 400; erros 500 passam a ter mensagem genérica.
- `PUT /pedidos/<id>/status` com pedido inexistente — 404 em vez de 200.
Out of scope / recommended follow-ups: autenticação real por token/sessão nas rotas de escrita (produtos, pedidos) e de leitura de usuários; soft delete via coluna `ativo` e devolução de estoque no cancelamento (mudam regras de negócio); upgrade major de flask-cors 6.0.0 validado com testes de CORS; testes automatizados.

================================
Total: 23 findings
================================
