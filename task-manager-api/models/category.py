import re

from sqlalchemy import func, select

from database import db
from models.clock import utcnow
from models.constants import COLOR_PATTERN, DEFAULT_CATEGORY_COLOR
from models.errors import NotFoundError, ValidationError


class Category(db.Model):
    __tablename__ = 'categories'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    description = db.Column(db.String(300), nullable=True)
    color = db.Column(db.String(7), default=DEFAULT_CATEGORY_COLOR)
    created_at = db.Column(db.DateTime, default=utcnow)

    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'description': self.description,
            'color': self.color,
            'created_at': str(self.created_at),
        }

    @classmethod
    def get_or_404(cls, category_id):
        category = db.session.get(cls, category_id)
        if category is None:
            raise NotFoundError('Categoria não encontrada')
        return category

    @classmethod
    def list_with_task_counts(cls):
        from models.task import Task

        rows = db.session.execute(
            select(cls, func.count(Task.id))
            .outerjoin(Task, Task.category_id == cls.id)
            .group_by(cls.id)
            .order_by(cls.id)
        ).all()
        return [{**category.to_dict(), 'task_count': count} for category, count in rows]

    @classmethod
    def create(cls, data):
        if not isinstance(data, dict) or not data:
            raise ValidationError('Dados inválidos')
        if not data.get('name') or not isinstance(data['name'], str):
            raise ValidationError('Nome é obrigatório')
        category = cls(
            name=data['name'],
            description=_validate_description(data.get('description', '')),
            color=_validate_color(data.get('color', DEFAULT_CATEGORY_COLOR)),
        )
        db.session.add(category)
        db.session.commit()
        return category

    def update(self, data):
        if not isinstance(data, dict) or not data:
            raise ValidationError('Dados inválidos')
        if 'name' in data:
            if not data['name'] or not isinstance(data['name'], str):
                raise ValidationError('Nome é obrigatório')
            self.name = data['name']
        if 'description' in data:
            self.description = _validate_description(data['description'])
        if 'color' in data:
            self.color = _validate_color(data['color'])
        db.session.commit()
        return self

    def delete(self):
        # O relacionamento anula category_id das tasks vinculadas.
        db.session.delete(self)
        db.session.commit()


def _validate_description(description):
    if description is not None and not isinstance(description, str):
        raise ValidationError('Descrição inválida')
    return description


def _validate_color(color):
    if not isinstance(color, str) or not re.match(COLOR_PATTERN, color):
        raise ValidationError('Cor inválida. Use o formato #RRGGBB')
    return color
