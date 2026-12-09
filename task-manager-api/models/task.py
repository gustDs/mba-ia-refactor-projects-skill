from datetime import datetime

from sqlalchemy import func, select
from sqlalchemy.orm import joinedload

from database import db
from models.category import Category
from models.clock import utcnow
from models.constants import (
    CLOSED_TASK_STATUSES, DEFAULT_PRIORITY, DEFAULT_TASK_STATUS, DUE_DATE_FORMAT,
    MAX_PRIORITY, MAX_TITLE_LENGTH, MIN_PRIORITY, MIN_TITLE_LENGTH, TASK_STATUSES,
)
from models.errors import NotFoundError, ValidationError
from models.user import User

# Campos devolvidos por GET /users/<id>/tasks.
USER_TASK_FIELDS = ('id', 'title', 'description', 'status', 'priority', 'created_at', 'due_date', 'overdue')


class Task(db.Model):
    __tablename__ = 'tasks'

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, nullable=True)
    status = db.Column(db.String(50), default=DEFAULT_TASK_STATUS)
    priority = db.Column(db.Integer, default=DEFAULT_PRIORITY)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)
    category_id = db.Column(db.Integer, db.ForeignKey('categories.id'), nullable=True)
    created_at = db.Column(db.DateTime, default=utcnow)
    updated_at = db.Column(db.DateTime, default=utcnow, onupdate=utcnow)
    due_date = db.Column(db.DateTime, nullable=True)
    tags = db.Column(db.String(500), nullable=True)

    user = db.relationship('User', backref='tasks')
    category = db.relationship('Category', backref='tasks')

    def is_overdue(self, now=None):
        now = now or utcnow()
        return bool(self.due_date and self.due_date < now and self.status not in CLOSED_TASK_STATUSES)

    def to_dict(self, include_overdue=False, include_names=False, fields=None):
        data = {
            'id': self.id,
            'title': self.title,
            'description': self.description,
            'status': self.status,
            'priority': self.priority,
            'user_id': self.user_id,
            'category_id': self.category_id,
            'created_at': str(self.created_at),
            'updated_at': str(self.updated_at),
            'due_date': str(self.due_date) if self.due_date else None,
            'tags': self.tags.split(',') if self.tags else [],
        }
        if include_overdue:
            data['overdue'] = self.is_overdue()
        if include_names:
            data['user_name'] = self.user.name if self.user else None
            data['category_name'] = self.category.name if self.category else None
        if fields:
            data = {key: data[key] for key in fields}
        return data

    @classmethod
    def get_or_404(cls, task_id):
        task = db.session.get(cls, task_id)
        if task is None:
            raise NotFoundError('Task não encontrada')
        return task

    @classmethod
    def list_with_relations(cls):
        query = select(cls).options(joinedload(cls.user), joinedload(cls.category)).order_by(cls.id)
        return db.session.execute(query).scalars().unique().all()

    @classmethod
    def list_by_user(cls, user_id):
        return db.session.execute(select(cls).filter_by(user_id=user_id).order_by(cls.id)).scalars().all()

    @classmethod
    def search(cls, text='', status='', priority='', user_id=''):
        query = select(cls).order_by(cls.id)
        if text:
            query = query.where(db.or_(cls.title.like(f'%{text}%'), cls.description.like(f'%{text}%')))
        if status:
            query = query.where(cls.status == status)
        if priority:
            query = query.where(cls.priority == _int_param(priority, 'Prioridade inválida'))
        if user_id:
            query = query.where(cls.user_id == _int_param(user_id, 'user_id inválido'))
        return db.session.execute(query).scalars().all()

    @classmethod
    def overdue_query(cls, now):
        return select(cls).where(
            cls.due_date.is_not(None), cls.due_date < now, cls.status.not_in(CLOSED_TASK_STATUSES)
        ).order_by(cls.id)

    @classmethod
    def stats(cls):
        by_status = dict(db.session.execute(select(cls.status, func.count()).group_by(cls.status)).all())
        overdue = db.session.execute(select(func.count()).select_from(cls.overdue_query(utcnow()).subquery())).scalar()
        total = sum(by_status.values())
        done = by_status.get('done', 0)
        return {
            'total': total,
            'pending': by_status.get('pending', 0),
            'in_progress': by_status.get('in_progress', 0),
            'done': done,
            'cancelled': by_status.get('cancelled', 0),
            'overdue': overdue,
            'completion_rate': round((done / total) * 100, 2) if total > 0 else 0,
        }

    @classmethod
    def create(cls, data):
        task = cls(**_parse_task_data(data, creating=True))
        db.session.add(task)
        db.session.commit()
        return task

    def update(self, data):
        for field, value in _parse_task_data(data, creating=False).items():
            setattr(self, field, value)
        self.updated_at = utcnow()
        db.session.commit()
        return self

    def delete(self):
        db.session.delete(self)
        db.session.commit()


def _int_param(value, message):
    try:
        return int(value)
    except (TypeError, ValueError):
        raise ValidationError(message)


def _is_int(value):
    return isinstance(value, int) and not isinstance(value, bool)


def _parse_task_data(data, creating):
    """Valida o payload de criação/atualização na mesma ordem e com as mesmas mensagens da API."""
    if not isinstance(data, dict) or not data:
        raise ValidationError('Dados inválidos')
    fields = {}

    if creating or 'title' in data:
        title = data.get('title')
        if creating and not title:
            raise ValidationError('Título é obrigatório')
        if not isinstance(title, str):
            raise ValidationError('Título inválido')
        if len(title) < MIN_TITLE_LENGTH:
            raise ValidationError('Título muito curto')
        if len(title) > MAX_TITLE_LENGTH:
            raise ValidationError('Título muito longo')
        fields['title'] = title

    if creating or 'description' in data:
        description = data.get('description', '') if creating else data['description']
        if description is not None and not isinstance(description, str):
            raise ValidationError('Descrição inválida')
        fields['description'] = description

    if creating or 'status' in data:
        status = data.get('status', DEFAULT_TASK_STATUS)
        if status not in TASK_STATUSES:
            raise ValidationError('Status inválido')
        fields['status'] = status

    if creating or 'priority' in data:
        priority = data.get('priority', DEFAULT_PRIORITY)
        if not _is_int(priority):
            raise ValidationError('Prioridade inválida')
        if not MIN_PRIORITY <= priority <= MAX_PRIORITY:
            raise ValidationError(f'Prioridade deve ser entre {MIN_PRIORITY} e {MAX_PRIORITY}')
        fields['priority'] = priority

    for key, model, not_found in (('user_id', User, 'Usuário não encontrado'),
                                  ('category_id', Category, 'Categoria não encontrada')):
        if creating or key in data:
            value = data.get(key)
            if value:
                if not _is_int(value):
                    raise ValidationError(f'{key} inválido')
                if db.session.get(model, value) is None:
                    raise NotFoundError(not_found)
            fields[key] = value

    if creating or 'due_date' in data:
        due_date = data.get('due_date')
        if due_date:
            try:
                fields['due_date'] = datetime.strptime(due_date, DUE_DATE_FORMAT)
            except (TypeError, ValueError):
                raise ValidationError('Formato de data inválido. Use YYYY-MM-DD')
        else:
            fields['due_date'] = None

    if 'tags' in data:
        tags = data['tags']
        if isinstance(tags, list) and all(isinstance(tag, str) for tag in tags):
            tags = ','.join(tags)
        elif tags is not None and not isinstance(tags, str):
            raise ValidationError('Tags inválidas')
        if tags or not creating:
            fields['tags'] = tags

    return fields
