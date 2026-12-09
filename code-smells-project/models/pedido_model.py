from database.connection import get_db
from models.constants import STATUS_PEDIDO_INICIAL, STATUS_PEDIDO_VALIDOS
from models.errors import NotFoundError, ValidationError

PEDIDOS_COM_ITENS_SQL = """
    SELECT p.id, p.usuario_id, p.status, p.total, p.criado_em,
           i.produto_id, i.quantidade, i.preco_unitario, pr.nome AS produto_nome
    FROM pedidos p
    LEFT JOIN itens_pedido i ON i.pedido_id = p.id
    LEFT JOIN produtos pr ON pr.id = i.produto_id
"""


def _is_inteiro(valor):
    return isinstance(valor, int) and not isinstance(valor, bool)


def _validar_criacao(dados):
    if not isinstance(dados, dict) or not dados:
        raise ValidationError("Dados inválidos")
    usuario_id = dados.get("usuario_id")
    itens = dados.get("itens", [])
    if not usuario_id:
        raise ValidationError("Usuario ID é obrigatório")
    if not _is_inteiro(usuario_id):
        raise ValidationError("Usuario ID inválido")
    if not itens:
        raise ValidationError("Pedido deve ter pelo menos 1 item")
    if not isinstance(itens, list):
        raise ValidationError("Itens inválidos")
    for item in itens:
        if not (
            isinstance(item, dict)
            and _is_inteiro(item.get("produto_id"))
            and _is_inteiro(item.get("quantidade"))
            and item["quantidade"] > 0
        ):
            raise ValidationError("Item de pedido inválido: produto_id e quantidade (> 0) são obrigatórios")
    return usuario_id, itens


def criar(dados):
    usuario_id, itens = _validar_criacao(dados)
    db = get_db()
    with db:  # commit no sucesso, rollback em qualquer exceção
        total = 0
        linhas = []
        for item in itens:
            produto_id, quantidade = item["produto_id"], item["quantidade"]
            produto = db.execute("SELECT nome, preco, estoque FROM produtos WHERE id = ?", (produto_id,)).fetchone()
            if produto is None:
                raise ValidationError(f"Produto {produto_id} não encontrado")
            if produto["estoque"] < quantidade:
                raise ValidationError(f"Estoque insuficiente para {produto['nome']}")
            total += produto["preco"] * quantidade
            linhas.append((produto_id, quantidade, produto["preco"], produto["nome"]))

        pedido_id = db.execute(
            "INSERT INTO pedidos (usuario_id, status, total) VALUES (?, ?, ?)",
            (usuario_id, STATUS_PEDIDO_INICIAL, total),
        ).lastrowid

        for produto_id, quantidade, preco, nome in linhas:
            # Decremento condicional: evita estoque negativo sob concorrência.
            baixa = db.execute(
                "UPDATE produtos SET estoque = estoque - ? WHERE id = ? AND estoque >= ?",
                (quantidade, produto_id, quantidade),
            )
            if baixa.rowcount == 0:
                raise ValidationError(f"Estoque insuficiente para {nome}")
            db.execute(
                "INSERT INTO itens_pedido (pedido_id, produto_id, quantidade, preco_unitario) VALUES (?, ?, ?, ?)",
                (pedido_id, produto_id, quantidade, preco),
            )
    return {"pedido_id": pedido_id, "total": total}


def listar(usuario_id=None):
    query, params = PEDIDOS_COM_ITENS_SQL, ()
    if usuario_id is not None:
        query += " WHERE p.usuario_id = ?"
        params = (usuario_id,)
    query += " ORDER BY p.id, i.id"

    pedidos = {}
    for row in get_db().execute(query, params).fetchall():
        pedido = pedidos.setdefault(row["id"], {
            "id": row["id"],
            "usuario_id": row["usuario_id"],
            "status": row["status"],
            "total": row["total"],
            "criado_em": row["criado_em"],
            "itens": [],
        })
        if row["produto_id"] is not None:
            pedido["itens"].append({
                "produto_id": row["produto_id"],
                "produto_nome": row["produto_nome"] or "Desconhecido",
                "quantidade": row["quantidade"],
                "preco_unitario": row["preco_unitario"],
            })
    return list(pedidos.values())


def atualizar_status(pedido_id, dados):
    novo_status = dados.get("status", "") if isinstance(dados, dict) else ""
    if novo_status not in STATUS_PEDIDO_VALIDOS:
        raise ValidationError("Status inválido")
    db = get_db()
    with db:
        cursor = db.execute("UPDATE pedidos SET status = ? WHERE id = ?", (novo_status, pedido_id))
    if cursor.rowcount == 0:
        raise NotFoundError("Pedido não encontrado")
    return novo_status
