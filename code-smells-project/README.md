# code-smells-project

API de E-commerce em Python/Flask usada como entrada do desafio `refactor-arch`.

## Como rodar

```bash
pip install -r requirements.txt
python app.py
```

A aplicação sobe em `http://127.0.0.1:5000`. O banco SQLite (`loja.db`) é criado automaticamente no primeiro boot, já com produtos e usuários de exemplo (senhas gravadas com hash).

A configuração vem de variáveis de ambiente — veja `.env.example`. Para expor na rede use `HOST=0.0.0.0`; para usar `POST /admin/reset-db` defina `ADMIN_TOKEN` e envie o header `X-Admin-Token`.

> Um `loja.db` criado pela versão anterior guarda senhas em texto puro e não funciona com o login atual: apague-o para recriar o seed.

## Estrutura

```
app.py            # create_app() + runner
config/           # settings lidos do ambiente
database/         # conexão por requisição, schema e seed
models/           # acesso a dados, regras de negócio e validação por domínio
services/         # notificações
controllers/      # fluxo de cada requisição
routes/           # blueprints (URL + método → controller)
middlewares/      # tratamento de erros e autorização admin
```
