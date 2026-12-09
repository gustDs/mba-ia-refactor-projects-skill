import re

from sqlalchemy import func, select
from werkzeug.security import check_password_hash, generate_password_hash

from database import db
from models.clock import utcnow
from models.constants import (
    DEFAULT_ROLE, EMAIL_PATTERN, MIN_PASSWORD_LENGTH, PRIVILEGED_ROLES, USER_ROLES,
)
from models.errors import AuthError, ConflictError, ForbiddenError, NotFoundError, ValidationError


class User(db.Model):
    __tablename__ = 'users'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(150), unique=True, nullable=False)
    password = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(50), default=DEFAULT_ROLE)
    active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=utcnow)

    def to_dict(self):
        # Nunca inclui o hash da senha.
        return {
            'id': self.id,
            'name': self.name,
            'email': self.email,
            'role': self.role,
            'active': self.active,
            'created_at': str(self.created_at),
        }

    def set_password(self, raw_password):
        self.password = generate_password_hash(raw_password)

    def check_password(self, raw_password):
        return check_password_hash(self.password, raw_password)

    def is_admin(self):
        return self.role == 'admin'

    @classmethod
    def get_or_404(cls, user_id):
        user = db.session.get(cls, user_id)
        if user is None:
            raise NotFoundError('Usuário não encontrado')
        return user

    @classmethod
    def list_with_task_counts(cls):
        from models.task import Task

        rows = db.session.execute(
            select(cls, func.count(Task.id))
            .outerjoin(Task, Task.user_id == cls.id)
            .group_by(cls.id)
            .order_by(cls.id)
        ).all()
        return [{**user.to_dict(), 'task_count': count} for user, count in rows]

    @classmethod
    def find_by_email(cls, email):
        return db.session.execute(select(cls).filter_by(email=email)).scalar_one_or_none()

    @classmethod
    def create(cls, data, allow_privileged_role=False):
        if not isinstance(data, dict) or not data:
            raise ValidationError('Dados inválidos')
        name, email, password = data.get('name'), data.get('email'), data.get('password')
        role = data.get('role', DEFAULT_ROLE)

        if not name or not isinstance(name, str):
            raise ValidationError('Nome é obrigatório')
        if not email or not isinstance(email, str):
            raise ValidationError('Email é obrigatório')
        if not password or not isinstance(password, str):
            raise ValidationError('Senha é obrigatória')
        _validate_email(email)
        if len(password) < MIN_PASSWORD_LENGTH:
            raise ValidationError(f'Senha deve ter no mínimo {MIN_PASSWORD_LENGTH} caracteres')
        if cls.find_by_email(email):
            raise ConflictError('Email já cadastrado')
        _validate_role(role, allow_privileged_role)

        user = cls(name=name, email=email, role=role)
        user.set_password(password)
        db.session.add(user)
        db.session.commit()
        return user

    def update(self, data, allow_privileged_role=False):
        if not isinstance(data, dict) or not data:
            raise ValidationError('Dados inválidos')
        if 'name' in data:
            if not data['name'] or not isinstance(data['name'], str):
                raise ValidationError('Nome é obrigatório')
            self.name = data['name']
        if 'email' in data:
            _validate_email(data['email'])
            existing = User.find_by_email(data['email'])
            if existing and existing.id != self.id:
                raise ConflictError('Email já cadastrado')
            self.email = data['email']
        if 'password' in data:
            if not isinstance(data['password'], str) or len(data['password']) < MIN_PASSWORD_LENGTH:
                raise ValidationError('Senha muito curta')
            self.set_password(data['password'])
        if 'role' in data and data['role'] != self.role:
            _validate_role(data['role'], allow_privileged_role, changing=True)
            self.role = data['role']
        if 'active' in data:
            if not isinstance(data['active'], bool):
                raise ValidationError('Campo active deve ser booleano')
            self.active = data['active']
        db.session.commit()
        return self

    def delete(self):
        from models.task import Task

        db.session.execute(db.delete(Task).where(Task.user_id == self.id))
        db.session.delete(self)
        db.session.commit()

    @classmethod
    def authenticate(cls, data):
        if not isinstance(data, dict) or not data:
            raise ValidationError('Dados inválidos')
        email, password = data.get('email'), data.get('password')
        if not isinstance(email, str) or not isinstance(password, str) or not email or not password:
            raise ValidationError('Email e senha são obrigatórios')
        user = cls.find_by_email(email)
        if user is None or not user.check_password(password):
            raise AuthError('Credenciais inválidas')
        if not user.active:
            raise ForbiddenError('Usuário inativo')
        return user


def _validate_email(email):
    if not isinstance(email, str) or not re.match(EMAIL_PATTERN, email):
        raise ValidationError('Email inválido')


def _validate_role(role, allow_privileged_role, changing=False):
    if role not in USER_ROLES:
        raise ValidationError('Role inválido')
    if (changing or role in PRIVILEGED_ROLES) and not allow_privileged_role:
        raise ForbiddenError('Atribuir papel requer autorização de administrador')
