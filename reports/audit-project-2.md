================================
ARCHITECTURE AUDIT REPORT
================================
Project: ecommerce-api-legacy
Stack:   JavaScript (Node.js 22.12) + Express 4.22.1 (SQLite em memória via sqlite3 5.1.7, SQL cru com callbacks)
Files:   3 analyzed | ~180 lines of code
Architecture: Monolith — a classe `AppManager` cria o banco, faz schema/seed, registra rotas e contém todas as regras; não há camadas
Date:    2026-12-09

## Summary
CRITICAL: 5 | HIGH: 5 | MEDIUM: 6 | LOW: 5

| Severity | Count | Findings |
|---|---|---|
| CRITICAL | 5 | F-01, F-02, F-03, F-04, F-05 |
| HIGH | 5 | F-06, F-07, F-08, F-09, F-10 |
| MEDIUM | 6 | F-11, F-12, F-13, F-14, F-15, F-16 |
| LOW | 5 | F-17, F-18, F-19, F-20, F-21 |

## Findings

### F-01 [CRITICAL] Hardcoded Secrets (AP-02)
File: src/utils.js:2-5
Evidence: Static analysis
Description: O objeto `config` traz credenciais literais: `dbUser: "admin_master"`, `dbPass: "senha_super_secreta_prod_123"`, `paymentGatewayKey: "pk_live_1234567890abcdef"` (formato de chave live) e `smtpUser`.
Impact: Qualquer pessoa com acesso ao repositório obtém a chave de produção do gateway de pagamento e a senha do banco; rotação exige alterar código.
Recommendation: `src/config/index.js` lendo `process.env`, sem defaults reais; `.env.example` documentando as variáveis. (Playbook: T-02)

### F-02 [CRITICAL] Insecure Password Handling (AP-03)
File: src/utils.js:17-23; src/AppManager.js:18, 68
Evidence: Runtime-confirmed — `badCrypto("senhaforte")`, `badCrypto("senha123")` e `badCrypto("se")` produzem o mesmo valor `c2c2c2c2c2`; `"123456"` e `"123"` produzem `MTMTMTMTMT`.
Description: O "hash" repete os 2 primeiros caracteres do base64 da senha e trunca em 10 caracteres — depende só do início da senha e é reversível. Senha ausente vira `"123456"` (`badCrypto(p || "123456")`). O seed grava a senha `'123'` em texto puro.
Impact: Senhas triviais de descobrir e colisões em massa (qualquer senha iniciada por "se" é equivalente); contas criadas sem senha têm senha conhecida.
Recommendation: `crypto.scryptSync` com salt aleatório (`node:crypto`, sem dependência nova), seed passando pela mesma função, senha obrigatória (400 se ausente). (Playbook: T-03)

### F-03 [CRITICAL] Missing Authentication / Authorization (AP-04)
File: src/AppManager.js:80-129, 131-137, 40, 66-75
Evidence: Runtime-confirmed — `GET /api/admin/financial-report` respondeu 200 sem credenciais com nomes de alunos e receita; `DELETE /api/users/2` apagou um usuário anonimamente; `POST /api/checkout` com o e-mail `leonan@fullcycle.com.br` e senha errada matriculou a conta do Leonan (200, `enrollment_id: 4`).
Description: Rotas administrativas e destrutivas não têm nenhuma verificação. O checkout reutiliza uma conta existente apenas pelo e-mail, ignorando a senha enviada.
Impact: Vazamento de dados financeiros e pessoais, exclusão de contas por qualquer um e compras em nome de terceiros.
Recommendation: Middleware `requireAdmin` (token via config) no relatório e no delete; no checkout, exigir que a senha confira para reutilizar a conta (401 caso contrário). (Playbook: T-04)

### F-04 [CRITICAL] Sensitive Data Exposure (AP-05)
File: src/AppManager.js:45
Evidence: Runtime-confirmed — log do servidor: `Processando cartão 4111222233334444 na chave pk_live_1234567890abcdef`.
Description: Cada checkout escreve no log o número completo do cartão e a chave do gateway de pagamento.
Impact: Dados de cartão (PCI) e segredo de produção persistidos em logs acessíveis a operação/ferramentas de observabilidade.
Recommendation: Logar só o cartão mascarado (`**** 4444`) e nunca a chave. (Playbook: T-05)

### F-05 [CRITICAL] God Class (AP-06)
File: src/AppManager.js:4-139
Evidence: Static analysis
Description: `AppManager` abre a conexão, cria schema e seed, registra as rotas, decide pagamento, cria usuários, matricula, audita, gera relatório financeiro e exclui usuários — 4 domínios (usuários, cursos, matrículas/pagamentos, relatórios) numa classe.
Impact: Nada é testável isoladamente; qualquer mudança arrisca todo o fluxo.
Recommendation: Separar em `config/`, `database/`, `models/`, `services/`, `controllers/`, `routes/` e `middlewares/` com `app.js` como composition root. (Playbook: T-06)

### F-06 [HIGH] Debug / Verbose Error Output (AP-07)
File: src/app.js:5-6, 12-14
Evidence: Runtime-confirmed — `POST /api/checkout` com JSON malformado retornou o stack trace HTML com caminhos absolutos do servidor (`C:\Desafios MBA\...\node_modules\body-parser\...`).
Description: Sem `NODE_ENV` e sem middleware de erro, o handler padrão do Express devolve stack traces ao cliente.
Impact: Exposição de estrutura de diretórios, dependências e versões, útil para ataques.
Recommendation: Middleware de erro próprio que responde mensagem genérica e loga o detalhe no servidor. (Playbook: T-02, T-12)

### F-07 [HIGH] Misplaced Business Logic (AP-08)
File: src/AppManager.js:43-48, 66-75, 81-127
Evidence: Static analysis
Description: A aprovação de pagamento (`cc.startsWith("4") ? "PAID" : "DENIED"`), a regra de "criar ou reaproveitar usuário" e o cálculo de receita por curso estão dentro dos handlers HTTP.
Impact: Regras de negócio críticas (pagamento, receita) acopladas ao Express e impossíveis de testar sem HTTP.
Recommendation: Regras em models (`userModel`, `reportModel`) e serviço de checkout/pagamento; controllers só orquestram. (Playbook: T-07)

### F-08 [HIGH] Global Mutable State (AP-10)
File: src/utils.js:9-15, 25
Evidence: Static analysis (log confirma escritas: `[LOG] Salvando no cache: last_checkout_2`)
Description: `globalCache` é um objeto de módulo sem limite nem expiração, escrito a cada checkout e nunca lido; `totalRevenue` é um primitivo exportado por cópia (nunca atualizado por quem importa).
Impact: Crescimento de memória sem limite (uma chave por usuário) e falsa sensação de estado compartilhado.
Recommendation: Remover ambos (não há leitores). (Playbook: T-08)

### F-09 [HIGH] Tight Coupling (AP-11)
File: src/AppManager.js:7; src/app.js:8-10
Evidence: Static analysis
Description: O construtor instancia `new sqlite3.Database(':memory:')` e todos os handlers usam `this.db` diretamente; não há como injetar outro banco ou um gateway de pagamento falso.
Impact: Testes exigem patch de módulos; trocar banco ou gateway exige reescrever a classe.
Recommendation: Criar o banco e os serviços no composition root (`app.js`) e injetá-los em models/controllers. (Playbook: T-08)

### F-10 [HIGH] Data Integrity Risks (AP-12)
File: src/AppManager.js:50-63, 66-72, 131-137
Evidence: Runtime-confirmed — `DELETE /api/users/999` (inexistente) respondeu 200 "Usuário deletado"; após `DELETE /api/users/2` o relatório passou a listar o aluno como `Unknown` com pagamentos ainda contabilizados.
Description: Matrícula, pagamento e auditoria são inserts encadeados sem transação (falha no meio deixa matrícula sem pagamento). O usuário é criado antes da decisão de pagamento — pagamento recusado deixa a conta criada. O delete não verifica existência e deixa matrículas/pagamentos órfãos (a própria mensagem de resposta admite).
Impact: Receita e matrículas inconsistentes, contas fantasmas e relatórios com dados órfãos.
Recommendation: `inTransaction` envolvendo usuário + matrícula + pagamento + auditoria, decisão de pagamento antes de qualquer escrita, delete com 404 e remoção de dependentes na mesma transação. (Playbook: T-09)

### F-11 [MEDIUM] N+1 Queries (AP-13)
File: src/AppManager.js:83-127
Evidence: Runtime-confirmed (efeito colateral) — a ordem dos cursos no relatório variou entre chamadas (`Docker` primeiro na chamada 1, `Clean Architecture` primeiro na chamada 7), porque a resposta depende da ordem de conclusão das queries paralelas.
Description: 1 query de cursos + 1 de matrículas por curso + 2 (usuário e pagamento) por matrícula.
Impact: Queries crescem com cursos × alunos; ordem de resposta não determinística.
Recommendation: Um único `LEFT JOIN` courses/enrollments/users/payments ordenado e agrupado em memória. (Playbook: T-10)

### F-12 [MEDIUM] Missing Input Validation (AP-14)
File: src/AppManager.js:29-35, 46
Evidence: Runtime-confirmed — `POST /api/checkout` com `"card": 4111` (número) lançou `TypeError: cc.startsWith is not a function` e **derrubou o processo Node** (servidor parou de responder).
Description: Só há checagem de presença (`!u || !e || !cid || !cc`); tipos de `card`, `c_id`, `eml` e `pwd` não são validados; `pwd` é opcional.
Impact: Uma única requisição mal formada derruba a API (negação de serviço); dados inválidos persistidos.
Recommendation: Validação de tipos/formatos no model, retornando 400. (Playbook: T-11)

### F-13 [MEDIUM] Scattered or Swallowed Error Handling (AP-15)
File: src/AppManager.js:57-61, 92-93, 104, 106, 133-135; src/app.js:5-14
Evidence: Runtime-confirmed — exceção dentro de callback não tratada encerrou o processo (ver F-12).
Description: Vários callbacks recebem `err` e o ignoram (auditoria, matrículas, usuário, pagamento, delete); em `92-93` um erro deixaria `enrollments` indefinido e quebraria o servidor. Não existe middleware de erro; respostas misturam texto puro (`"Erro DB"`) e JSON.
Impact: Falhas silenciosas (ex.: auditoria perdida sem aviso) e quedas do processo.
Recommendation: Helpers com Promise + `async/await`, `asyncHandler` e `errorHandler` centralizado mantendo o formato de resposta atual. (Playbook: T-12)

### F-14 [MEDIUM] Deprecated APIs and Obsolete Dependencies (AP-17)
File: package.json:10, 11
Evidence: Runtime-confirmed — `npm ci`: deprecated `glob@7.2.3`, `prebuild-install@7.1.3`, `gauge@4.0.4`, `tar@6.2.1`, `@npmcli/move-file@1.1.2` (todos via sqlite3). `npm audit`: 16 vulnerabilidades (2 critical, 7 high, 5 moderate, 2 low) — via sqlite3 (`tar` critical, `node-gyp`, `cacache`; correção só em `sqlite3@6.0.1`, major) e via express 4.22.1 (`proxy-addr` critical, `body-parser`, `path-to-regexp`, `qs`; correção sem breaking via `npm audit fix`). Nenhum `DeprecationWarning` em runtime e nenhuma API da tabela de depreciação no código.
Description: `sqlite3` é listado no catálogo como pacote sem manutenção com cadeia de build nativa obsoleta; árvore transitiva do express com advisories corrigíveis.
Impact: Exposição a CVEs conhecidos (incluindo path traversal no `tar` durante install e spoofing de IP no `proxy-addr`).
Recommendation: `npm audit fix` para a árvore do express; avaliar `sqlite3@6.0.1` (ou `better-sqlite3`) mantendo boot e baseline — se não for viável, registrar como follow-up. `node:sqlite` exige flag experimental no Node 22.12 (mudaria o comando de start). (Playbook: T-14)

### F-15 [MEDIUM] Side Effects Inline in Request Handlers (AP-18)
File: src/AppManager.js:45-46, 57, 59
Evidence: Static analysis
Description: "Gateway" de pagamento simulado inline, escrita de auditoria e cache dentro do fluxo do handler.
Impact: Integração real de pagamento ficaria acoplada ao HTTP; não há ponto único para trocar/mocar o gateway.
Recommendation: `services/paymentService.js` injetado; auditoria como método de model na mesma transação. (Playbook: T-16)

### F-16 [MEDIUM] Callback Hell (AP-19)
File: src/AppManager.js:37-77, 83-127
Evidence: Static analysis
Description: Checkout com 5 níveis de callbacks aninhados (`get → get → run → run → run`); relatório com contadores manuais (`coursesPending--`, `enrPending--`) para saber quando responder.
Impact: Fluxo e caminhos de erro difíceis de seguir; fonte direta dos erros ignorados de F-13 e da ordem não determinística de F-11.
Recommendation: Helpers `get/all/run` com Promise e `async/await`. (Playbook: T-15)

### F-17 [LOW] Magic Numbers and Hardcoded Enumerations (AP-20)
File: src/AppManager.js:46, 48, 108; src/utils.js:19, 22
Evidence: Static analysis
Description: Regra de aprovação pelo prefixo `"4"`, status `"PAID"`/`"DENIED"` como strings soltas, `10000` iterações e corte em `10` caracteres.
Impact: Regras escondidas em literais.
Recommendation: Constantes nomeadas (`PAYMENT_STATUS`, `APPROVED_CARD_PREFIX`). (Playbook: T-17)

### F-18 [LOW] Poor Naming (AP-21)
File: src/AppManager.js:29-33, 52, 89, 102
Evidence: Static analysis
Description: Variáveis `u`, `e`, `p`, `cid`, `cc`, `c`, `enr`, `enrId`. Os campos públicos `usr`, `eml`, `pwd`, `c_id`, `card` também são crípticos, mas fazem parte do contrato.
Impact: Leitura difícil em código que lida com pagamento.
Recommendation: Desestruturar com nomes claros (`{ usr: name, eml: email, ... }`), mantendo os campos da API. (Playbook: T-17)

### F-19 [LOW] Unused Imports and Dependencies (AP-22)
File: src/AppManager.js:2; src/utils.js:2-3, 5, 25
Evidence: Static analysis
Description: `totalRevenue` importado e nunca usado; `dbUser`, `dbPass`, `smtpUser` nunca lidos; `globalCache` exportado e nunca lido.
Impact: Ruído e segredos mantidos sem necessidade.
Recommendation: Remover. (Playbook: T-17)

### F-20 [LOW] Console as Logging (AP-23)
File: src/app.js:13; src/utils.js:13; src/AppManager.js:45
Evidence: Static analysis
Description: `console.log` para eventos operacionais, sem níveis.
Impact: Sem distinção entre info e erro.
Recommendation: Logger mínimo com níveis (`info`/`error`). (Playbook: T-17)

### F-21 [LOW] Non-idiomatic Code (AP-24)
File: src/AppManager.js:26, 29-33, 81, 86, 90, 132
Evidence: Static analysis
Description: `const self = this` convivendo com arrow functions; `let` em bindings nunca reatribuídos.
Impact: Ruído e risco de reatribuição acidental.
Recommendation: `const` e arrow/async functions. (Playbook: T-17)

## Deprecated APIs
| Location | Deprecated usage | Modern equivalent |
|---|---|---|
| package.json:11 | sqlite3@5.1.7 (sem manutenção; deps deprecated glob@7, tar@6, prebuild-install, gauge, @npmcli/move-file; advisories em tar/node-gyp) | sqlite3@6.0.1 ou better-sqlite3 (`node:sqlite` só sem flag a partir do Node 22.13) |
| package.json:10 | express@4.22.1 com transitivas vulneráveis (proxy-addr, body-parser, path-to-regexp, qs) | `npm audit fix` (mesmo major); Express 5 como follow-up |

Também verificado: tabela de APIs depreciadas do catálogo (`new Buffer`, `url.parse`, `createCipher`, `body-parser`, `app.del`, `req.param`, `res.json(obj, status)`) — nenhuma ocorrência; runtime sem `DeprecationWarning`.

## Checked and discarded (optional)
- AP-01 SQL Injection — todas as queries com entrada do usuário usam placeholders `?` (src/AppManager.js:37, 40, 50, 54, 57, 69, 92, 104, 106, 133); os INSERTs de seed (18-21) usam só literais constantes.
- AP-09 Layer Bypass — não há camadas para contornar; o problema está coberto por F-05.

## Refactoring plan (Phase 3 preview)
Target: Monolith → layout Node/Express de `mvc-guidelines.md`: `src/app.js` (composition root, `npm start` inalterado) + `config/index.js`, `database/{connection,query}.js`, `models/` (user, course, enrollment/payment, report), `services/paymentService.js`, `controllers/` (checkout, report, user), `routes/index.js`, `middlewares/{errorHandler,auth}.js`.
Planned transformations: T-02 (F-01, F-06), T-03 (F-02), T-04 (F-03), T-05 (F-04), T-06 (F-05), T-07 (F-07), T-08 (F-08, F-09), T-09 (F-10), T-10 (F-11), T-11 (F-12), T-12 (F-06, F-13), T-14 (F-14), T-15 (F-16), T-16 (F-15), T-17 (F-17, F-18, F-19, F-20, F-21)
Intentional contract changes (security):
- `GET /api/admin/financial-report` e `DELETE /api/users/:id` — exigem header `X-Admin-Token` (403 sem ele).
- `POST /api/checkout` com e-mail já cadastrado — exige a senha correta (401 caso contrário); `pwd` passa a ser obrigatório para novas contas.
- Entradas inválidas (ex.: `card` não-string) e JSON malformado — 400 em texto simples, sem stack trace e sem derrubar o processo.
- `DELETE /api/users/:id` — 404 para usuário inexistente; exclusão remove matrículas e pagamentos do usuário, e a mensagem deixa de afirmar dados sujos.
- Pagamento recusado não cria mais a conta do usuário.
- Relatório financeiro com ordem determinística (cursos por id).
Out of scope / recommended follow-ups: integração real de gateway de pagamento; autenticação de usuários (sessão/JWT) além do token admin; Express 5; persistência em arquivo (hoje o banco é em memória por decisão do projeto).

================================
Total: 21 findings
================================
