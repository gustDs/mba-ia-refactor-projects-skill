from database.connection import get_db
from models.constants import CATEGORIA_PADRAO, CATEGORIAS_VALIDAS, NOME_PRODUTO_MAX, NOME_PRODUTO_MIN
from models.errors import NotFoundError, ValidationError

CAMPOS = ("id", "nome", "descricao", "preco", "estoque", "categoria", "ativo", "criado_em")
CAMPOS_OBRIGATORIOS = (("nome", "Nome é obrigatório"), ("preco", "Preço é obrigatório"), ("estoque", "Estoque é obrigatório"))


def _to_dict(row):
    return {campo: row[campo] for campo in CAMPOS}


def _is_numero(valor):
    return isinstance(valor, (int, float)) and not isinstance(valor, bool)


def _float_opcional(valor, campo):
    if valor is None or valor == "":
        return None
    try:
        return float(valor)
    except ValueError:
        raise ValidationError(f"{campo} inválido")


def validar(dados):
    if not isinstance(dados, dict) or not dados:
        raise ValidationError("Dados inválidos")
    for campo, mensagem in CAMPOS_OBRIGATORIOS:
        if campo not in dados:
            raise ValidationError(mensagem)

    nome, preco, estoque = dados["nome"], dados["preco"], dados["estoque"]
    descricao = dados.get("descricao", "")
    categoria = dados.get("categoria", CATEGORIA_PADRAO)

    if not isinstance(nome, str):
        raise ValidationError("Nome inválido")
    if not isinstance(descricao, str):
        raise ValidationError("Descrição inválida")
    if not _is_numero(preco):
        raise ValidationError("Preço inválido")
    if not isinstance(estoque, int) or isinstance(estoque, bool):
        raise ValidationError("Estoque inválido")
    if preco < 0:
        raise ValidationError("Preço não pode ser negativo")
    if estoque < 0:
        raise ValidationError("Estoque não pode ser negativo")
    if len(nome) < NOME_PRODUTO_MIN:
        raise ValidationError("Nome muito curto")
    if len(nome) > NOME_PRODUTO_MAX:
        raise ValidationError("Nome muito longo")
    if categoria not in CATEGORIAS_VALIDAS:
        raise ValidationError("Categoria inválida. Válidas: " + str(CATEGORIAS_VALIDAS))
    return nome, descricao, preco, estoque, categoria


def listar():
    return [_to_dict(row) for row in get_db().execute("SELECT * FROM produtos").fetchall()]


def buscar_por_id(produto_id):
    row = get_db().execute("SELECT * FROM produtos WHERE id = ?", (produto_id,)).fetchone()
    if row is None:
        raise NotFoundError("Produto não encontrado")
    return _to_dict(row)


def buscar(termo, categoria=None, preco_min=None, preco_max=None):
    preco_min = _float_opcional(preco_min, "preco_min")
    preco_max = _float_opcional(preco_max, "preco_max")

    query, params = "SELECT * FROM produtos WHERE 1=1", []
    if termo:
        query += " AND (nome LIKE ? OR descricao LIKE ?)"
        params += [f"%{termo}%", f"%{termo}%"]
    if categoria:
        query += " AND categoria = ?"
        params.append(categoria)
    if preco_min is not None:
        query += " AND preco >= ?"
        params.append(preco_min)
    if preco_max is not None:
        query += " AND preco <= ?"
        params.append(preco_max)
    return [_to_dict(row) for row in get_db().execute(query, params).fetchall()]


def criar(dados):
    valores = validar(dados)
    db = get_db()
    with db:
        cursor = db.execute(
            "INSERT INTO produtos (nome, descricao, preco, estoque, categoria) VALUES (?, ?, ?, ?, ?)", valores
        )
    return cursor.lastrowid


def atualizar(produto_id, dados):
    buscar_por_id(produto_id)
    db = get_db()
    with db:
        db.execute(
            "UPDATE produtos SET nome = ?, descricao = ?, preco = ?, estoque = ?, categoria = ? WHERE id = ?",
            (*validar(dados), produto_id),
        )


def deletar(produto_id):
    buscar_por_id(produto_id)
    db = get_db()
    with db:
        db.execute("DELETE FROM produtos WHERE id = ?", (produto_id,))
