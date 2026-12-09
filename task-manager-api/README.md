# task-manager-api

API de Task Manager em Python/Flask usada como entrada do desafio `refactor-arch`.

## Como rodar

```bash
pip install -r requirements.txt
python seed.py
python app.py
```

A aplicação sobe em `http://127.0.0.1:5000`. O `seed.py` popula o banco SQLite (`instance/tasks.db`) com usuários, categorias e tasks de exemplo — **rode-o antes do primeiro boot**, caso contrário os endpoints vão retornar listas vazias.

A configuração vem de variáveis de ambiente (veja `.env.example`). Para expor na rede use `HOST=0.0.0.0`. Operações administrativas (`DELETE /users/<id>`, criar usuário `admin`/`manager`, alterar `role`) exigem o header `X-Admin-Token` com o valor de `ADMIN_TOKEN`.

> As senhas agora são gravadas com hash seguro (werkzeug). Um banco criado pela versão anterior (MD5) não autentica: rode `python seed.py` de novo.

## Estrutura

```
app.py          # create_app() + runner
config/         # settings lidos do ambiente
database.py     # instância do SQLAlchemy
models/         # entidades, regras, validação e consultas (task, user, category, report)
controllers/    # fluxo de cada requisição
routes/         # blueprints (URL + método → controller)
middlewares/    # tratamento de erros e autorização admin
seed.py         # dados de exemplo
```
