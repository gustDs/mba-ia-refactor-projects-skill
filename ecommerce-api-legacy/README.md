# ecommerce-api-legacy

LMS API (com fluxo de checkout) em Node.js/Express usada como entrada do desafio `refactor-arch`.

## Como rodar

```bash
npm install
npm start
```

A aplicação sobe em `http://localhost:3000`. O banco SQLite é em memória e já carrega seeds automaticamente no boot.

A configuração vem de variáveis de ambiente (veja `.env.example`). As rotas `/api/admin/financial-report` e `DELETE /api/users/:id` exigem o header `X-Admin-Token` com o valor de `ADMIN_TOKEN`; sem ele definido, respondem 403.

```bash
ADMIN_TOKEN=meu-token npm start
```

Exemplos de requisições estão em `api.http`.

## Estrutura

```
src/
├── app.js            # composition root: cria banco, models, services e rotas
├── config/           # variáveis de ambiente
├── database/         # conexão, schema, seed e helpers async/transação
├── models/           # acesso a dados e regras (usuários, cursos, matrículas, relatório)
├── services/         # checkout e gateway de pagamento (simulado)
├── controllers/      # fluxo de cada requisição
├── routes/           # URL + método → controller
└── middlewares/      # tratamento de erros e autorização admin
```
