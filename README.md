# Refatoração Arquitetural Automatizada com a skill `refactor-arch`

Desafio do módulo **Desenvolvimento de Software e Aplicações com IA** do MBA em Engenharia de Software com IA.

Este repositório (fork de [devfullcycle/mba-ia-refactor-projects-skill](https://github.com/devfullcycle/mba-ia-refactor-projects-skill)) contém uma skill para o **Claude Code** chamada `refactor-arch`. Ela audita uma codebase de qualquer stack e, com confirmação humana, refatora o projeto para o padrão **MVC**, validando que a aplicação continua funcionando. A skill foi executada nos três projetos legados fornecidos:

| Projeto | Stack | Perfil | Findings (C/H/M/L) | Resultado |
|---|---|---|---|---|
| `code-smells-project` | Python + Flask 3.1 | Monolito cru | 23 (6/6/6/5) | MVC completo, 19/19 endpoints OK |
| `ecommerce-api-legacy` | Node.js + Express 4 | God Class | 21 (5/5/6/5) | MVC completo, todos os endpoints OK |
| `task-manager-api` | Python + Flask 3.0 + SQLAlchemy | Camadas de fachada | 17 (3/3/6/5) | Camadas completadas, 22/22 endpoints OK |

**Onde está cada entregável:**
- Skill: `<projeto>/.claude/skills/refactor-arch/` (`SKILL.md` + 5 arquivos de referência; cópia idêntica nos três projetos)
- Relatórios de auditoria (saída da Fase 2): `reports/audit-project-{1,2,3}.md`
- Código refatorado: commitado em cada pasta de projeto (um commit por projeto)

---

## Análise Manual

### Metodologia

Cada projeto foi analisado em duas etapas:

1. **Leitura integral do código**, registrando cada problema com arquivo e linha.
2. **Execução da aplicação original** (sem nenhuma alteração), exercitando todos os endpoints para (a) registrar um *baseline* de comportamento — usado depois para validar a refatoração — e (b) confirmar na prática os achados da leitura.

Achados marcados com ✅ foram **reproduzidos em execução**. Hipóteses que não se confirmaram foram descartadas (ver nota no projeto 3).

A classificação segue a escala de severidades do desafio (CRITICAL / HIGH / MEDIUM / LOW).

### Resumo

| Projeto | Stack | CRITICAL | HIGH | MEDIUM | LOW | Total |
|---|---|---|---|---|---|---|
| code-smells-project | Python 3 + Flask 3.1.1 + sqlite3 | 5 | 4 | 5 | 3 | 17 |
| ecommerce-api-legacy | Node.js + Express 4.22.1 + sqlite3 | 6 | 3 | 5 | 3 | 17 |
| task-manager-api | Python 3 + Flask 3.0.0 + SQLAlchemy | 4 | 2 | 6 | 3 | 15 |

---

### Projeto 1 — code-smells-project (Python/Flask, API de E-commerce)

**Visão geral:** monolito em 4 arquivos (~780 linhas), 19 endpoints, 4 tabelas (produtos, usuarios, pedidos, itens_pedido). Existe um `controllers.py` e um `models.py`, mas os nomes não correspondem às responsabilidades: o model concentra acesso a dados, regra de negócio e serialização; há SQL também no controller e no `app.py`.

| ID | Sev. | Problema | Local | Por que importa |
|---|---|---|---|---|
| P1-01 | CRITICAL | SQL Injection: todas as queries montadas por concatenação de string ✅ | `models.py:28, 48, 58, 68, 92, 110, 127, 140, 149, 174, 280, 291` | No login (`:110`), o email `' OR 1=1 --` autentica como **Admin** sem senha. Qualquer campo de entrada vira vetor de ataque ao banco. |
| P1-02 | CRITICAL | Endpoints administrativos sem autenticação, incluindo execução de SQL arbitrário ✅ | `app.py:47-57` (`/admin/reset-db`), `app.py:59-78` (`/admin/query`) | Qualquer cliente lê a senha do admin via `/admin/query` ou apaga o banco inteiro via `/admin/reset-db`. |
| P1-03 | CRITICAL | Credenciais hardcoded e expostas pela própria API ✅ | `app.py:7`; `controllers.py:286-289` | A `SECRET_KEY` está no código-fonte **e** é devolvida no `GET /health`, junto com o path do banco e o modo debug. |
| P1-04 | CRITICAL | Senhas em texto puro, retornadas pela API ✅ | `database.py:76-78`; `models.py:83, 98, 127` | `GET /usuarios` lista a senha de todos os usuários. Um único vazamento compromete todas as contas. |
| P1-05 | CRITICAL | God module: `models.py` mistura acesso a dados, regra de negócio e serialização de 4 domínios | `models.py:1-314` | Impossível testar ou alterar um domínio sem risco aos outros; não há fronteira de responsabilidade. |
| P1-06 | HIGH | Modo debug ativo escutando em `0.0.0.0` ✅ | `app.py:8, 88` | O debugger do Werkzeug exposto na rede permite execução de código remoto (protegido apenas por um PIN impresso no log). |
| P1-07 | HIGH | Estado global mutável: conexão única compartilhada entre threads | `database.py:4-11` | `check_same_thread=False` + conexão global = condições de corrida sob concorrência; impede injeção de dependência e testes isolados. |
| P1-08 | HIGH | Regra de negócio na camada de dados, sem atomicidade | `models.py:133-169` (pedido), `models.py:256-262` (desconto) | Validação de estoque, cálculo de total e baixa de estoque são "check-then-act" sem transação: dois pedidos simultâneos podem deixar estoque negativo. |
| P1-09 | HIGH | Violação de camadas: SQL direto no controller e no `app.py` | `controllers.py:266-274`; `app.py:49-76` | Acesso a dados espalhado em 3 camadas; qualquer mudança de schema exige caçar SQL pelo projeto. |
| P1-10 | MEDIUM | Validação de entrada ausente ✅ | `controllers.py:195-203` (pedido); `database.py:30` (email sem `UNIQUE`) | Pedido com quantidade `-10` foi aceito com total **-R$ 2.999** e o estoque **subiu** de 30 para 40. Item sem `produto_id` gera 500. |
| P1-11 | MEDIUM | Queries N+1 na listagem de pedidos | `models.py:187-193`, `models.py:219-225` | 1 query por pedido + 1 por item: o custo cresce com o volume de dados. |
| P1-12 | MEDIUM | Efeitos colaterais (notificações) acoplados ao controller, com bug funcional ✅ | `controllers.py:208-210`, `controllers.py:247-250` | "Email/SMS/push" são `print`s no meio do fluxo HTTP. Ao cancelar um pedido, a mensagem diz "Devolver estoque", mas o estoque **não** é devolvido. |
| P1-13 | MEDIUM | Tratamento de erro disperso, vazando detalhes internos ✅ | `controllers.py` (18 blocos `try/except Exception`, ex.: `:10-12`, `:60-62`) | Cada handler devolve `str(e)` ao cliente (ex.: `{"erro": "'produto_id'"}`); não há handler centralizado. |
| P1-14 | MEDIUM | Código duplicado | `models.py:12-21, 31-40, 304-313` (row→dict); `models.py:171-233` (duas funções quase idênticas) | Correções precisam ser replicadas manualmente em várias cópias. |
| P1-15 | LOW | Magic numbers e listas hardcoded | `models.py:257-262` (faixas de desconto); `controllers.py:47-50, 52, 242` | Regras de negócio sem nome; mudar uma faixa de desconto exige ler o código. |
| P1-16 | LOW | Imports não usados e sombreamento do builtin `id` | `models.py:2`; `database.py:2`; `controllers.py:56, 160` | Ruído e risco de bugs sutis. |
| P1-17 | LOW | `print` no lugar de logging estruturado | `controllers.py:8, 57, 106, 161, 179` | Sem níveis de log nem destino configurável; inviável em produção. |

**APIs deprecated:** nenhuma identificada (Flask 3.1.1 e uso de `sqlite3` atuais).

---

### Projeto 2 — ecommerce-api-legacy (Node.js/Express, LMS com checkout)

**Visão geral:** 3 arquivos (~180 linhas), 3 endpoints, banco SQLite em memória com 5 tabelas (users, courses, enrollments, payments, audit_logs). Toda a aplicação vive na classe `AppManager`. **Destaque positivo:** as queries são parametrizadas — não há SQL Injection.

| ID | Sev. | Problema | Local | Por que importa |
|---|---|---|---|---|
| P2-01 | CRITICAL | Segredos hardcoded (senha do banco, chave **live** do gateway, usuário SMTP) | `utils.js:2-5` | Qualquer pessoa com acesso ao repositório tem as credenciais de produção. |
| P2-02 | CRITICAL | Número do cartão e chave do gateway gravados em log ✅ | `AppManager.js:45` | Cada checkout imprime o cartão completo e a `pk_live`. Violação direta de PCI-DSS. |
| P2-03 | CRITICAL | God Class: `AppManager` faz conexão, schema, seed, roteamento e regra de negócio | `AppManager.js:4-139` | Nenhuma separação de responsabilidades; o banco é instanciado no construtor (`:7`), sem injeção de dependência. |
| P2-04 | CRITICAL | Checkout em nome de outro usuário: email existente ignora a senha ✅ | `AppManager.js:40, 73-75` | Uma compra como "Intruso" com o email de outro aluno foi registrada **na conta dele**. Falsificação de identidade. |
| P2-05 | CRITICAL | Endpoints administrativos sem autenticação ✅ | `AppManager.js:80` (relatório financeiro), `AppManager.js:131` (delete de usuário) | Qualquer cliente lê nomes e valores pagos, ou apaga usuários. |
| P2-06 | CRITICAL | "Hash" de senha quebrado e senha padrão ✅ | `utils.js:17-23`; `AppManager.js:68` | `badCrypto` repete os 2 primeiros caracteres do base64: `senhaforte`, `senha_qualquer` e `se` geram o **mesmo** hash. Sem senha, assume `123456`. |
| P2-07 | HIGH | Regra de negócio (aprovação de pagamento) dentro da rota | `AppManager.js:43-48` | "Aprovado se o cartão começa com 4", sem abstração de gateway: impossível testar ou trocar o provedor. |
| P2-08 | HIGH | Estado global mutável, com bug | `utils.js:9-15` | `globalCache` cresce sem limite (vazamento de memória); `totalRevenue` é exportado como primitivo (cópia) e nunca atualizado. |
| P2-09 | HIGH | Callback hell e checkout sem transação | `AppManager.js:37-78` (6 níveis), `AppManager.js:50-56` | Se o insert do pagamento falha, a matrícula fica gravada sem pagamento. O aninhamento torna o fluxo ilegível. |
| P2-10 | MEDIUM | N+1 com efeito multiplicador no relatório | `AppManager.js:89-106` | 1 query por curso + 2 por matrícula. A ordem do resultado muda entre chamadas ✅ (async sem controle). |
| P2-11 | MEDIUM | Erros de banco ignorados | `AppManager.js:57, 92-93, 104, 106, 133` | Em `:93`, se a query falhar, `enrollments.length` sobre `undefined` derruba o processo (não reproduzido; risco teórico). |
| P2-12 | MEDIUM | Delete sem verificação nem cascata ✅ | `AppManager.js:131-136` | Responde 200 para usuário inexistente; ao apagar um real, matrículas e pagamentos ficam órfãos (relatório passa a mostrar "Unknown"). |
| P2-13 | MEDIUM | Dependências deprecated/vulneráveis ✅ | `package.json:10-11` | O pacote `sqlite3` está sem manutenção (traz 9 pacotes deprecated e um `tar` com CVE crítico); Express 4.22.1 está em modo manutenção e defasado (`proxy-addr` crítico). `npm audit`: 16 vulnerabilidades. Equivalentes modernos: `better-sqlite3`/`node:sqlite` e Express 5. |
| P2-14 | MEDIUM | Respostas inconsistentes e validação pobre | `AppManager.js:35, 38, 48` (texto) vs `:60` (JSON) | Clientes precisam tratar dois formatos; email e cartão não são validados. |
| P2-15 | LOW | Nomes crípticos | `AppManager.js:29-33` (`u`, `e`, `p`, `cid`, `cc`) | Leitura exige decifrar cada variável. |
| P2-16 | LOW | Magic numbers/strings | `AppManager.js:46` (`"4"`); `utils.js:19, 22` (`10000`, `10`) | Regras sem nome nem explicação. |
| P2-17 | LOW | Padrões pré-ES6 | `AppManager.js:26` (`const self = this`); `let` onde caberia `const` | Mistura de estilos dificulta a leitura e esconde intenção de imutabilidade. |

---

### Projeto 3 — task-manager-api (Python/Flask, Task Manager)

**Visão geral:** 15 arquivos (~1.160 linhas), 22 endpoints em 3 blueprints, 3 tabelas (users, categories, tasks) via SQLAlchemy. Já possui pastas `models/`, `routes/`, `services/` e `utils/`, mas **a organização é de fachada**: `NotificationService`, `process_task_data`, `Task.is_overdue()`, `validate_status()`, `validate_priority()` e as constantes de `helpers.py` têm **zero usos** — as rotas reimplementam tudo.

| ID | Sev. | Problema | Local | Por que importa |
|---|---|---|---|---|
| P3-01 | CRITICAL | Ausência total de autenticação; token falso ✅ | `routes/user_routes.py:210`; todas as rotas | O login devolve `fake-jwt-token-<id>`, previsível e nunca verificado. Nenhum endpoint exige identidade. |
| P3-02 | CRITICAL | Escalada de privilégio: `role` aceito do corpo da requisição ✅ | `routes/user_routes.py:52, 71` | `POST /users` com `"role":"admin"` cria um administrador sem qualquer autenticação. |
| P3-03 | CRITICAL | Senha em MD5 sem salt, e hash devolvido pela API ✅ | `models/user.py:21, 29, 32`; `routes/user_routes.py:33, 85, 129, 209` | O próprio login retorna `81dc9bdb...` = MD5 de `1234`, reversível por tabela de lookup. |
| P3-04 | CRITICAL | Segredos hardcoded | `app.py:13`; `services/notification_service.py:7-10` | `SECRET_KEY` e credenciais SMTP no código-fonte. |
| P3-05 | HIGH | Debug ativo em `0.0.0.0`, expondo tracebacks ✅ | `app.py:34` | Erros 500 devolvem o traceback HTML completo do Werkzeug ao cliente. |
| P3-06 | HIGH | Fat routes: regra de negócio nas rotas, camada de serviço inexistente na prática | `routes/task_routes.py:85-154`; `routes/report_routes.py:12-101`; `services/notification_service.py` (não usado) | Validação, cálculo de atraso e agregações vivem nas rotas, que acessam o ORM diretamente. As abstrações existentes foram ignoradas. |
| P3-07 | MEDIUM | Lógica de "task atrasada" duplicada 6 vezes, ignorando `Task.is_overdue()` | `task_routes.py:30-39, 71-80, 283-287`; `user_routes.py:171-180`; `report_routes.py:33-43, 132-135` | Mudar a regra exige alterar 6 lugares; o método do model (`task.py:50`) é código morto. |
| P3-08 | MEDIUM | Queries N+1 | `task_routes.py:42, 51`; `user_routes.py:22`; `report_routes.py:56, 163` | Consultas por item em loops; o `/reports/summary` faz ~13 counts que caberiam num `GROUP BY`. |
| P3-09 | MEDIUM | Validações que viram erro 500 ✅ | `task_routes.py:113, 182, 261`; `report_routes.py:197` | `priority:"alta"` → `TypeError`; `?priority=abc` → `ValueError`; `PUT /categories` com corpo `null` → `TypeError`. |
| P3-10 | MEDIUM | `except:` nu engolindo erros | `task_routes.py:62, 137, 204, 236`; `user_routes.py:130, 149`; `report_routes.py:186, 207, 221` | Esconde a causa real dos erros e captura até `KeyboardInterrupt`/`SystemExit`. |
| P3-11 | MEDIUM | APIs deprecated ✅ | `datetime.utcnow()` — 22 ocorrências (ex.: `models/task.py:15-16`, `task_routes.py:31`); `Query.get()` — 16 ocorrências (ex.: `task_routes.py:42, 67`) | Ambas emitiram warnings em runtime. Equivalentes: `datetime.now(timezone.utc)` e `db.session.get(Model, id)`. |
| P3-12 | MEDIUM | Dependências com vulnerabilidades conhecidas ✅ | `requirements.txt:1-6` | `pip-audit`: 22 vulnerabilidades (flask 3.0.0, flask-cors 4.0.0, requests 2.31.0, marshmallow, python-dotenv). |
| P3-13 | LOW | Imports e dependências não usados | `app.py:7`; `task_routes.py:7`; `user_routes.py:6`; `report_routes.py:7-8`; `utils/helpers.py:3-7`; `requirements.txt:4-6` | `requests`, `marshmallow` e `python-dotenv` nunca são importados — removê-los elimina parte das CVEs de P3-12. |
| P3-14 | LOW | Magic numbers | `task_routes.py:96-99, 113`; `user_routes.py:64`; `report_routes.py:45, 129` | As constantes já existem em `helpers.py:110-116`, mas não são usadas. |
| P3-15 | LOW | Código verboso e não idiomático | `models/task.py:38-48`; `models/user.py:34-38`; `task_routes.py:141` | `if x: return True else: return False`; `type(x) == list` em vez de `isinstance`. |

**Hipótese descartada:** suspeitou-se que deletar uma categoria deixaria tasks órfãs. Em execução, o relacionamento do SQLAlchemy zera o `category_id` das tasks automaticamente — o comportamento é correto e o item não entrou na lista.

---

### Padrões transversais (insumo para a skill)

Problemas que aparecem em mais de um projeto e, por isso, viraram entradas prioritárias no catálogo de anti-patterns:

| Padrão | P1 | P2 | P3 |
|---|---|---|---|
| Segredos hardcoded | ✔ | ✔ | ✔ |
| Senha sem hash adequado / exposta na API | ✔ | ✔ | ✔ |
| Endpoints sensíveis sem autenticação | ✔ | ✔ | ✔ |
| Debug ativo em produção | ✔ | | ✔ |
| Regra de negócio fora da camada certa | ✔ | ✔ | ✔ |
| Queries N+1 | ✔ | ✔ | ✔ |
| Validação de entrada ausente → erro 500 | ✔ | ✔ | ✔ |
| Tratamento de erro disperso ou silencioso | ✔ | ✔ | ✔ |
| Estado global mutável | ✔ | ✔ | |
| APIs/dependências deprecated | | ✔ | ✔ |
| Abstrações existentes ignoradas (código morto) | | | ✔ |

---

## Construção da Skill

### Estrutura

```
.claude/skills/refactor-arch/
├── SKILL.md                          # roteiro: 3 fases, regras inegociáveis, quando ler cada referência
└── references/
    ├── project-analysis.md           # Fase 1 — heurísticas de detecção de stack, banco, arquitetura e baseline
    ├── anti-patterns-catalog.md      # Fase 2 — 24 anti-patterns com sinais de detecção e severidade
    ├── audit-report-template.md      # Fase 2 — formato padronizado do relatório
    ├── mvc-guidelines.md             # Fase 3 — arquitetura-alvo: camadas, regras de dependência, layout por stack
    └── refactoring-playbook.md       # Fase 3 — 17 transformações com código antes/depois
```

São **5 arquivos de referência, um para cada área de conhecimento exigida**, o que torna fácil verificar que nenhuma ficou de fora. O conjunto tem ~1.750 linhas e nenhum arquivo passa das 500 linhas recomendadas pela documentação do Claude Code.

### Decisões de design

**O `SKILL.md` é um roteiro, não uma enciclopédia.** Ele abre com uma tabela que diz qual referência ler no início de cada fase. Assim o catálogo e o playbook, que são os arquivos mais longos, só entram no contexto quando a fase que precisa deles começa (*progressive disclosure*).

**Frontmatter:**
- `disable-model-invocation: true` — a skill modifica arquivos, então só roda quando o usuário digita `/refactor-arch`, nunca por iniciativa do modelo.
- `argument-hint: [report-path]` — o caminho do relatório é um argumento opcional (`/refactor-arch reports/audit-project-1.md`). Sem argumento, a skill salva em `reports/audit-<pasta>.md`. Isso mantém a skill genérica: ela não precisa "saber" que um projeto é o número 1.

**Seis regras inegociáveis no `SKILL.md`:**
1. Nenhum arquivo do projeto muda antes da confirmação da Fase 3.
2. Evidência acima de suposição: todo valor e todo finding apontam para um arquivo, uma linha, um manifesto ou um comportamento observado.
3. Agnóstica de stack: detectar primeiro, aplicar com os idiomas da stack detectada.
4. Preservar o contrato externo (rotas, campos, formatos, comando de start); as únicas mudanças permitidas são correções de segurança, listadas como *intencionais*.
5. Validação honesta: ✓ só para verificação que de fato rodou e passou.
6. Não commitar nem dar push — controle de versão é decisão do usuário.

**A Fase 1 captura um baseline de comportamento.** Antes de qualquer mudança, a skill sobe a aplicação original e exercita todos os endpoints (leituras primeiro, destrutivos por último, com backup do banco). Sem esse "antes", a Fase 3 não teria como provar que nada quebrou — e foi exatamente o que eu precisei fazer à mão na análise manual.

**A Fase 2 tem três saídas possíveis:** `y` (refatora), `n` (encerra sem mudar nada) ou um pedido de ajuste ("pule o F-07"), que gera um plano ajustado e uma nova confirmação.

**A Fase 3 valida depois de cada grupo de mudanças**, na ordem definida pelo playbook (config → dados → regras → controllers/rotas → erros → segurança → deprecated → async → limpezas), e termina reexecutando **todo** o baseline com uma tabela "antes × depois" por endpoint.

### Catálogo de anti-patterns

O catálogo nasceu da análise manual: cada padrão transversal virou uma entrada, e cada entrada tem quatro partes — *o que é* (definição independente de linguagem), *sinais de detecção* (formas de código e regex concretos, em Python e JS), *impacto* e **"Not a finding"** (o que parece o problema mas não é).

| Severidade | Anti-patterns | Por que entraram |
|---|---|---|
| CRITICAL | AP-01 SQL Injection · AP-02 Hardcoded Secrets · AP-03 Insecure Password Handling · AP-04 Missing Auth · AP-05 Sensitive Data Exposure · AP-06 God Class | Apareceram nos três projetos (exceto SQLi, só no P1) e foram todos confirmados em execução: login sem senha, senhas e `secret_key` devolvidas pela API, cartão no log, admin criado por qualquer um. |
| HIGH | AP-07 Debug in Production · AP-08 Misplaced Business Logic · AP-09 Layer Bypass · AP-10 Global Mutable State · AP-11 Tight Coupling · AP-12 Data Integrity | São as violações de MVC/SOLID do enunciado. AP-12 (transações e deletes) entrou porque o P1 deixava o estoque ficar negativo e o P2 gravava matrícula sem pagamento. |
| MEDIUM | AP-13 N+1 · AP-14 Input Validation · AP-15 Error Handling · AP-16 Duplicated Logic / Ignored Abstractions · AP-17 Deprecated APIs & Dependencies · AP-18 Inline Side Effects · AP-19 Callback Hell | AP-16 tem um sinal específico para o P3: "função definida no model e nunca chamada, com a lógica repetida na rota". AP-17 é exigência do enunciado. |
| LOW | AP-20 Magic Numbers · AP-21 Poor Naming · AP-22 Unused Imports & Deps · AP-23 Print as Logging · AP-24 Non-idiomatic Code | Legibilidade; AP-21 avisa que renomear campos públicos da API quebra clientes. |

**APIs deprecated (AP-17)** usam três fontes de detecção: uma tabela de APIs obsoletas com o equivalente moderno (Python, SQLAlchemy, Flask, Node, Express), os warnings de runtime (rodar o app com `-W default`) e os sinais do gerenciador de pacotes (`npm audit`, `pip-audit`, avisos de `deprecated` no install).

### Como a skill se mantém agnóstica de tecnologia

- **Nenhuma referência cita os projetos do desafio.** O catálogo fala em "SQL montado por concatenação", nunca em "o `models.py`".
- **Detecção por evidência:** linguagem pelo manifesto, framework pelo manifesto *e* pelo import, versão pelo lockfile quando o manifesto tem range (`^4.18.2` → 4.22.1 resolvido).
- **Sinais em duas linguagens** (Python e JS) e a instrução de procurar a "forma equivalente" em outras stacks.
- **Layout-alvo por stack** no `mvc-guidelines.md` (Flask e Express, com orientação para Django, Spring, Laravel), sempre preservando o comando de start original.
- **Plano adaptado ao ponto de partida:** a Fase 1 classifica o projeto em *Monolith*, *Partially layered* ou *MVC*, e cada classe tem um plano diferente — reconstrução completa, completar as camadas existentes ou só correções pontuais.

### Desafios encontrados e como resolvi

1. **Corrigir sem quebrar.** O enunciado pede para eliminar os problemas *e* manter os endpoints respondendo — mas remover a senha das respostas ou proteger `/admin/query` muda o contrato. Resolvi com as *ground rules* do playbook: o contrato externo é preservado, e só se quebra contrato por segurança, sempre listado como "intentional contract change" no resumo da Fase 3.
2. **Falsos positivos.** No P3, `Task.title.like(f'%{query}%')` tem cara de SQL Injection, mas o SQLAlchemy faz o bind do valor. Sem a seção "Not a finding" do AP-01, a skill acusaria um problema inexistente. Na execução, ela descartou o AP-01 explicitamente nos relatórios dos projetos 2 (queries com placeholder `?`) e 3 (o `.like()` do ORM), citando as linhas — e no projeto 1, onde a injeção é real, separou as queries vulneráveis das que só usam literais constantes.
3. **Meu próprio erro na análise manual.** Eu supus que deletar uma categoria no P3 deixaria tasks órfãs; ao executar, vi que o ORM zera o `category_id`. Transformei isso em regra no AP-12 ("verifique se o ORM já faz cascade antes de reportar") — e na execução a skill testou a mesma hipótese em runtime e a descartou com evidência.
4. **Projeto parcialmente organizado.** O P3 já tinha `models/`, `routes/`, `services/` e `utils/`, mas boa parte era código morto. A tabela "Adapting to the starting point" do `mvc-guidelines.md` fez a skill manter `routes/` como camada View, adicionar só `controllers/`, `config/` e `middlewares/`, e remover `services/` e `utils/` sem uso — em vez de reconstruir tudo.
5. **Upgrade de dependências.** Trocar pacotes pode quebrar a aplicação. A regra do T-14 manda fazer o upgrade só se instalar, bootar e passar no baseline; caso contrário, vira follow-up. No P2 a skill subiu o `sqlite3` para 6.0.1 e aplicou `npm audit fix`, mas deixou duas vulnerabilidades como follow-up porque só saem com Express 5 ou `overrides` — conferi, e o `npm audit fix` de fato não as resolve.
6. **Informação que envelhece.** O catálogo descrevia o pacote npm `sqlite3` como "sem manutenção", mas ele ganhou a versão 6.0.1 em março de 2026. A skill não errou porque o AP-17 manda olhar os sinais do gerenciador de pacotes, não só a tabela — lição: tabelas estáticas precisam de uma fonte viva ao lado.
7. **Carregamento da skill.** Na primeira tentativa o Claude Code respondeu `No commands match "/refactor-arch"`: ele foi aberto na raiz do repositório, e skills de projeto são carregadas da pasta onde o Claude Code inicia (e das pastas acima), não das subpastas. Solução: iniciar o Claude Code de dentro de cada projeto — o que também é o que o enunciado pede.
8. **Influência do ambiente.** Skills, plugins e instruções pessoais do Claude Code (`~/.claude`) também são carregados quando a skill roda, e podem influenciar detalhes da execução. Isso não alterou o resultado — relatórios e transformações seguem os IDs `AP-xx`/`T-xx` da `refactor-arch` —, mas, para reprodutibilidade, recomendo executar em ambiente limpo (ver "Como Executar").

**Iterações:** a skill atingiu todos os critérios de aceite **na primeira execução** em cada projeto; não foi necessário ajustar os arquivos de referência entre as rodadas. O investimento ficou antes: a análise manual executada (e não só lida) alimentou o catálogo com sinais concretos e com os casos de "Not a finding".

---

## Resultados

### Resumo dos relatórios de auditoria

| Projeto | CRITICAL | HIGH | MEDIUM | LOW | Total | Achados manuais cobertos |
|---|---|---|---|---|---|---|
| 1 — code-smells-project | 6 | 6 | 6 | 5 | **23** | 17 / 17 |
| 2 — ecommerce-api-legacy | 5 | 5 | 6 | 5 | **21** | 17 / 17 |
| 3 — task-manager-api | 3 | 3 | 6 | 5 | **17** | 15 / 15 |

Em todos os projetos a skill encontrou **todos** os problemas da análise manual e foi além. Exemplos do que ela achou e eu não:
- **P1:** produto com apóstrofo (`Livro D'Avila`) dava 500 — a SQL Injection afetava até usuários legítimos; `PUT /pedidos/999/status` respondia 200; deletar produto apagava o histórico dos pedidos.
- **P2:** enviar `"card": 4111` (número em vez de texto) **derrubava o processo inteiro** — risco que eu tinha deixado como teórico; pagamento recusado criava o usuário mesmo assim; JSON malformado devolvia stack trace com caminhos absolutos.
- **P3:** mapeou os 29 locais com `utcnow()`/`Query.get()` a partir dos warnings de runtime.

Ela também corrigiu um erro meu: na análise manual eu tinha contado 21 endpoints no P1; são **19** (eu havia misturado cenários testados com endpoints).

### Antes e depois

**Projeto 1 — monolito → MVC completo**
```
ANTES                              DEPOIS
code-smells-project/               code-smells-project/
├── app.py                         ├── app.py                 # create_app() + runner
├── controllers.py                 ├── .env.example
├── models.py                      ├── config/settings.py
├── database.py                    ├── database/connection.py # conexão por requisição (flask.g), schema, seed
└── requirements.txt               ├── models/                # produto, usuario, pedido, relatorio, constants, errors
                                   ├── controllers/           # produto, usuario, pedido, relatorio, sistema
                                   ├── routes/                # blueprints (camada View)
                                   ├── middlewares/           # error_handler, auth
                                   ├── services/notification_service.py
                                   └── requirements.txt       # flask 3.1.3, flask-cors 6.0.0
```

**Projeto 2 — God Class → MVC completo**
```
ANTES                              DEPOIS
ecommerce-api-legacy/src/          ecommerce-api-legacy/src/
├── app.js                         ├── app.js                 # composition root (npm start inalterado)
├── AppManager.js   (141 linhas)   ├── config/index.js
└── utils.js                       ├── logger.js
                                   ├── database/              # connection, query (promises + transação)
                                   ├── models/                # user, course, enrollment, report, constants, errors
                                   ├── services/              # checkoutService, paymentService
                                   ├── controllers/           # checkout, report, user
                                   ├── routes/index.js        # camada View
                                   └── middlewares/           # errorHandler, auth
```

**Projeto 3 — camadas de fachada → camadas completas**
```
ANTES
task-manager-api/
├── app.py  database.py  seed.py
├── models/    task, user, category          # ORM + métodos que ninguém chamava
├── routes/    task, user, report            # validação, queries, regras e serialização
├── services/  notification_service          # nunca importado
└── utils/     helpers                       # quase tudo sem uso

DEPOIS
task-manager-api/
├── app.py  database.py  seed.py  .env.example
├── config/       settings.py                                         # novo
├── models/       task, user, category, report, clock, constants, errors
├── controllers/  task, user, category, report, system                # novo
├── routes/       task, user, report, category, system                # mantido como camada View, só wiring
└── middlewares/  error_handler, auth                                 # novo
(services/ e utils/ removidos: nenhum uso)
```

### Checklist de validação

Legenda: ✓ atendido · ◐ atendido parcialmente (detalhe na coluna ao lado)

| Item | P1 | P2 | P3 |
|---|---|---|---|
| **Fase 1 — Análise** | | | |
| Linguagem detectada corretamente | ✓ Python 3.14 | ✓ JavaScript (Node 22) | ✓ Python 3.14 |
| Framework detectado corretamente | ✓ Flask 3.1.1 | ✓ Express 4.22.1 (via lockfile) | ✓ Flask 3.0.0 + Flask-SQLAlchemy |
| Domínio descrito corretamente | ✓ E-commerce | ✓ LMS com checkout | ✓ Task Manager |
| Número de arquivos condiz com a realidade | ✓ 4 | ✓ 3 | ✓ 15 |
| **Fase 2 — Auditoria** | | | |
| Relatório segue o template | ✓ | ✓ | ✓ |
| Cada finding tem arquivo e linhas exatos | ✓ | ✓ | ✓ |
| Findings ordenados CRITICAL → LOW | ✓ | ✓ | ✓ |
| Mínimo de 5 findings | ✓ 23 | ✓ 21 | ✓ 17 |
| Detecção de APIs deprecated | ✓ nenhuma API; deps vulneráveis | ✓ sqlite3, Express 4 | ✓ `utcnow`, `Query.get` |
| Pausa e pede confirmação antes da Fase 3 | ✓ | ✓ | ✓ |
| **Fase 3 — Refatoração** | | | |
| Estrutura de diretórios segue MVC | ✓ | ✓ | ✓ |
| Configuração extraída (sem hardcoded) | ✓ | ✓ | ✓ |
| Models criados para abstrair dados | ✓ | ✓ | ✓ |
| Views/Routes separadas | ✓ | ✓ | ✓ |
| Controllers concentram o fluxo | ✓ | ✓ | ✓ |
| Error handling centralizado | ✓ | ✓ | ✓ |
| Entry point claro | ✓ | ✓ | ✓ |
| Aplicação inicia sem erros | ✓ | ✓ | ✓ |
| Endpoints originais respondem corretamente | ✓ 19/19 | ✓ 3/3 | ✓ 22/22 |

Achados que ficaram **parciais**, registrados pela própria skill com ✗ na validação e mantidos como follow-up:
- **P1 — F-04 e F-12:** as rotas de escrita continuam sem autenticação, e cancelar pedido não devolve o estoque. As duas correções mudariam o comportamento para os clientes atuais (o critério de aceite é "endpoints respondem como antes"), então ficam como evolução.
- **P2 — F-03, F-12, F-14:** compras continuam sem sessão de usuário; e-mail e cartão sem validação de formato; 2 vulnerabilidades (`qs` e `tar`) só saem com Express 5 ou `overrides`.
- **P3 — F-03:** o token do login agora é aleatório, mas ainda não é verificado pelas outras rotas (autenticação real fica como follow-up).

### Validação independente (logs)

Além da validação feita pela própria skill, rodei cada projeto refatorado num ambiente separado, repetindo os testes da análise manual. Trechos dos logs:

**Projeto 1** — `ADMIN_TOKEN=tok123 python -W default app.py`
```
2026-12-09 18:38:18,246 INFO app: Servidor iniciado em http://127.0.0.1:5000
 * Serving Flask app 'app'
 * Debug mode: off

[SQLi login]            POST /login          401  {"erro":"Email ou senha inválidos","sucesso":false}
[login válido c/ hash]  POST /login          200  {"dados":{"email":"joao@email.com","id":2,...}}
[senhas em /usuarios]   campos: ['criado_em', 'email', 'id', 'nome', 'tipo']
[hash no banco]         ('admin@loja.com', 'scrypt:32768:8:1$Qrr7cXyWG9Kzk')
[health]                chaves: ['ambiente', 'counts', 'database', 'status', 'versao']
[apóstrofo]             POST /produtos       201  {"dados":{"id":11},"mensagem":"Produto criado"...}
[qtd negativa]          POST /pedidos        400  {"erro":"Item de pedido inválido: produto_id e quantidade (>0)..."}
[preco string]          POST /produtos       400  {"erro":"Preço inválido","sucesso":false}
[admin/query]           POST /admin/query    403  {"erro":"Execução de SQL arbitrário desabilitada"...}
[reset sem token]       POST /admin/reset-db 403  {"erro":"Acesso administrativo requerido"...}
[reset com token]       POST /admin/reset-db 200  {"mensagem":"Banco de dados resetado","sucesso":true}
pyflakes: ok | pip-audit: No known vulnerabilities found
```

**Projeto 2** — `ADMIN_TOKEN=tok123 node src/app.js`
```
[INFO] LMS API rodando na porta 3000

[checkout api.http]     POST /api/checkout   200  {"msg":"Sucesso","enrollment_id":2}
[recusado]              POST /api/checkout   400  Pagamento recusado
[Intruso]               POST /api/checkout   401  Credenciais inválidas
[dono, senha certa]     POST /api/checkout   200  {"msg":"Sucesso","enrollment_id":3}
[card numérico]         POST /api/checkout   400  Bad Request      (antes: processo morria)
[JSON malformado]       POST /api/checkout   400  Bad Request      (antes: stack trace)
[processo vivo?]        POST /api/checkout   200  {"msg":"Sucesso","enrollment_id":4}
[relatório sem token]   GET  /api/admin/financial-report  403  Acesso administrativo requerido
[relatório com token]   GET  /api/admin/financial-report  200  [{"course":"Clean Architecture","revenue":1994,...}]
[delete 999]            DELETE /api/users/999  404  Usuário não encontrado
[log de pagamento]      [INFO] Processando pagamento de 497 no cartão **** 4111
npm audit: 2 vulnerabilities (eram 16)
```

**Projeto 3** — `python seed.py && ADMIN_TOKEN=tok python -W default app.py`, rodando lado a lado com o código original
```
GETs comparados com o original (ignorando timestamps): corpos idênticos, exceto o campo
`password`, removido intencionalmente.

[login]                  POST /login          200  {"token":"Sy7J9L2goD8_kFO7tYHdj4Ncsq4p..."}  (antes: fake-jwt-token-1)
[cria admin sem token]   POST /users          403  {"error":"Atribuir papel requer autorização de administrador"}
[cria admin com token]   POST /users          201
[promove via PUT]        PUT  /users/2        403
[priority "alta"]        POST /tasks          400  {"error":"Prioridade inválida"}   (antes: 500 + traceback)
[?priority=abc]          GET  /tasks/search   400  {"error":"Prioridade inválida"}
[PUT category null]      PUT  /categories/1   400  {"error":"Dados inválidos"}
[delete user sem token]  DELETE /users/3      403
[hash no banco]          ('joao@email.com', 'scrypt:32768:8:1$l9DX6')
[warnings de runtime]    nenhum   (antes: 29 locais com utcnow/Query.get)
pyflakes: ok | pip-audit: No known vulnerabilities found | ORM em routes/controllers: nenhum
```

### Como a skill se comportou em stacks diferentes

- **Mesma skill, planos diferentes.** Nos dois monolitos (P1 e P2) ela classificou o projeto como *Monolith* e construiu o layout completo; no P3, classificou como *Partially layered* e preservou `models/` e `routes/`, adicionando só o que faltava e removendo o que era código morto. A tabela de adaptação do `mvc-guidelines.md` funcionou como esperado.
- **Idiomas de cada stack.** Em Flask usou `create_app()`, blueprints, `flask.g` para a conexão e `@app.errorhandler`; em Express, composition root com injeção de dependências, `express.Router`, `asyncHandler` e middleware de erro — os dois padrões descritos no playbook, sem misturar estilos.
- **Sem falsos positivos de SQL Injection** no P2 (placeholders) e no P3 (ORM), apesar de os três projetos usarem SQL.
- **Deprecated com evidência diferente em cada stack:** no P1 não havia API obsoleta (a seção ficou "None found" + dependências vulneráveis); no P2 os sinais vieram do npm (pacotes deprecated e audit); no P3, dos warnings de runtime do Python/SQLAlchemy.
- **Contrato preservado.** O formato de resposta original foi mantido em cada projeto — JSON `{"erro", "sucesso"}` no P1, texto simples nos erros do P2, `{"error"}` no P3 — mesmo com o error handler centralizado.
- **Honestidade na validação.** Nos três projetos a skill marcou ✗ em "zero anti-patterns" quando havia achados parciais, em vez de declarar sucesso total.

---

## Como Executar

### Pré-requisitos

- **Claude Code** instalado e autenticado (execução feita com a versão 2.1.286, modelo Opus 5.5).
- **Python 3.12+** para os projetos 1 e 3 (testado com 3.13 e 3.14).
- **Node.js 20.17+** para o projeto 2 (exigência do `sqlite3` 6.x; testado com 22).
- `git` e acesso à internet para instalar dependências (`pip`, `npm`).

**Recomendação de ambiente limpo:** skills e plugins *pessoais* do Claude Code (`~/.claude/skills`, plugins, `CLAUDE.md` global) também são carregados durante a execução e podem influenciar o resultado. Para reproduzir exatamente o comportamento da `refactor-arch`, execute num perfil sem skills/plugins pessoais ou desative-os temporariamente.

### Executar a skill

A skill é carregada da pasta onde o Claude Code é iniciado, por isso **cada execução começa de dentro do projeto**. O argumento opcional define onde o relatório será salvo (relativo à raiz do repositório).

```bash
git clone https://github.com/gustDs/mba-ia-refactor-projects-skill.git
cd mba-ia-refactor-projects-skill

# Projeto 1
cd code-smells-project
claude "/refactor-arch reports/audit-project-1.md"

# Projeto 2
cd ../ecommerce-api-legacy
claude "/refactor-arch reports/audit-project-2.md"

# Projeto 3
cd ../task-manager-api
claude "/refactor-arch reports/audit-project-3.md"
```

Em cada execução:
1. A **Fase 1** imprime o resumo da stack, o mapa da arquitetura e o baseline dos endpoints.
2. A **Fase 2** salva e imprime o relatório e pergunta `Proceed with refactoring (Phase 3)? [y/n]`. Revise o relatório antes de responder — nenhum arquivo do projeto é alterado até aqui.
3. A **Fase 3** refatora, valida (boot + reexecução do baseline) e imprime o resumo com a tabela antes × depois.

> Neste repositório os três projetos **já estão refatorados**. Para ver a skill trabalhando sobre o código original, crie uma cópia de trabalho do commit inicial e copie a skill para dentro do projeto desejado:
> ```bash
> git worktree add ../original 6d1ce62
> cp -r code-smells-project/.claude ../original/code-smells-project/
> cd ../original/code-smells-project && claude "/refactor-arch"
> ```

### Validar a refatoração manualmente

**Projeto 1 — code-smells-project**
```bash
cd code-smells-project
python -m venv .venv && .venv/bin/pip install -r requirements.txt   # Windows: .venv\Scripts\pip
ADMIN_TOKEN=troque-me .venv/bin/python app.py                        # sobe em http://127.0.0.1:5000

curl http://127.0.0.1:5000/produtos
curl -X POST http://127.0.0.1:5000/login -H "Content-Type: application/json" \
     -d '{"email":"joao@email.com","senha":"123456"}'
curl -X POST http://127.0.0.1:5000/admin/reset-db -H "X-Admin-Token: troque-me"
```
Se existir um `loja.db` criado pela versão antiga (senhas em texto puro), apague-o para que o seed seja recriado com hash.

**Projeto 2 — ecommerce-api-legacy**
```bash
cd ecommerce-api-legacy
npm ci
ADMIN_TOKEN=troque-me npm start                                      # sobe em http://localhost:3000
```
Use o `api.http` (as chamadas admin já levam `X-Admin-Token: {{adminToken}}`) ou:
```bash
curl -X POST http://localhost:3000/api/checkout -H "Content-Type: application/json" \
     -d '{"usr":"Guilherme","eml":"gui@fullcycle.com.br","pwd":"senhaforte","c_id":2,"card":"4111222233334444"}'
curl http://localhost:3000/api/admin/financial-report -H "X-Admin-Token: troque-me"
```

**Projeto 3 — task-manager-api**
```bash
cd task-manager-api
python -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python seed.py                                             # obrigatório antes do primeiro boot
ADMIN_TOKEN=troque-me .venv/bin/python app.py                        # sobe em http://127.0.0.1:5000

curl http://127.0.0.1:5000/tasks
curl http://127.0.0.1:5000/reports/summary
curl -X POST http://127.0.0.1:5000/login -H "Content-Type: application/json" \
     -d '{"email":"joao@email.com","password":"1234"}'
```

Cada projeto tem um `.env.example` com todas as variáveis de configuração. Sem `ADMIN_TOKEN`, as operações administrativas respondem 403 (comportamento seguro por padrão).

**O que conferir:** a aplicação sobe sem erros e sem deprecation warnings (`python -W default app.py`); os endpoints do baseline respondem com os mesmos status; as mudanças de contrato são apenas as listadas como intencionais no resumo da Fase 3 de cada projeto.
