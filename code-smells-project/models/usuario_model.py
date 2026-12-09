from werkzeug.security import check_password_hash, generate_password_hash

from database.connection import get_db
from models.constants import TIPO_USUARIO_PADRAO
from models.errors import AuthError, NotFoundError, ValidationError

# Nunca inclui a senha.
CAMPOS_PUBLICOS = ("id", "nome", "email", "tipo", "criado_em")


def _to_dict(row, campos=CAMPOS_PUBLICOS):
    return {campo: row[campo] for campo in campos}


def _texto(dados, campo):
    valor = dados.get(campo, "")
    return valor if isinstance(valor, str) else ""


def listar():
    return [_to_dict(row) for row in get_db().execute("SELECT * FROM usuarios").fetchall()]


def buscar_por_id(usuario_id):
    row = get_db().execute("SELECT * FROM usuarios WHERE id = ?", (usuario_id,)).fetchone()
    if row is None:
        raise NotFoundError("Usuário não encontrado")
    return _to_dict(row)


def criar(dados):
    if not isinstance(dados, dict) or not dados:
        raise ValidationError("Dados inválidos")
    nome, email, senha = _texto(dados, "nome"), _texto(dados, "email"), _texto(dados, "senha")
    if not nome or not email or not senha:
        raise ValidationError("Nome, email e senha são obrigatórios")

    db = get_db()
    with db:
        cursor = db.execute(
            "INSERT INTO usuarios (nome, email, senha, tipo) VALUES (?, ?, ?, ?)",
            (nome, email, generate_password_hash(senha), TIPO_USUARIO_PADRAO),
        )
    return cursor.lastrowid


def autenticar(dados):
    dados = dados if isinstance(dados, dict) else {}
    email, senha = _texto(dados, "email"), _texto(dados, "senha")
    if not email or not senha:
        raise ValidationError("Email e senha são obrigatórios")

    row = get_db().execute("SELECT * FROM usuarios WHERE email = ?", (email,)).fetchone()
    if row is None or not check_password_hash(row["senha"], senha):
        raise AuthError("Email ou senha inválidos")
    return _to_dict(row, ("id", "nome", "email", "tipo"))
