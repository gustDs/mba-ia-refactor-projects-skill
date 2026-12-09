from datetime import timedelta

from sqlalchemy import case, func, select

from database import db
from models.category import Category
from models.clock import utcnow
from models.constants import HIGH_PRIORITY_MAX, PRIORITY_LABELS, RECENT_ACTIVITY_DAYS, TASK_STATUSES
from models.task import Task
from models.user import User


def _completion_rate(done, total):
    return round((done / total) * 100, 2) if total > 0 else 0


def _count(*conditions):
    return db.session.execute(select(func.count(Task.id)).where(*conditions)).scalar()


def summary():
    now = utcnow()
    by_status = dict(db.session.execute(select(Task.status, func.count()).group_by(Task.status)).all())
    by_priority = dict(db.session.execute(select(Task.priority, func.count()).group_by(Task.priority)).all())
    overdue = db.session.execute(Task.overdue_query(now)).scalars().all()
    since = now - timedelta(days=RECENT_ACTIVITY_DAYS)

    productivity = db.session.execute(
        select(User.id, User.name, func.count(Task.id), func.coalesce(func.sum(case((Task.status == 'done', 1), else_=0)), 0))
        .outerjoin(Task, Task.user_id == User.id)
        .group_by(User.id)
        .order_by(User.id)
    ).all()

    return {
        'generated_at': str(utcnow()),
        'overview': {
            'total_tasks': sum(by_status.values()),
            'total_users': db.session.execute(select(func.count(User.id))).scalar(),
            'total_categories': db.session.execute(select(func.count(Category.id))).scalar(),
        },
        'tasks_by_status': {status: by_status.get(status, 0) for status in TASK_STATUSES},
        'tasks_by_priority': {label: by_priority.get(priority, 0) for priority, label in PRIORITY_LABELS.items()},
        'overdue': {
            'count': len(overdue),
            'tasks': [
                {
                    'id': task.id,
                    'title': task.title,
                    'due_date': str(task.due_date),
                    'days_overdue': (now - task.due_date).days,
                }
                for task in overdue
            ],
        },
        'recent_activity': {
            'tasks_created_last_7_days': _count(Task.created_at >= since),
            'tasks_completed_last_7_days': _count(Task.status == 'done', Task.updated_at >= since),
        },
        'user_productivity': [
            {
                'user_id': user_id,
                'user_name': name,
                'total_tasks': total,
                'completed_tasks': completed,
                'completion_rate': _completion_rate(completed, total),
            }
            for user_id, name, total, completed in productivity
        ],
    }


def user_report(user_id):
    user = User.get_or_404(user_id)
    tasks = Task.list_by_user(user_id)
    now = utcnow()
    counts = {status: sum(task.status == status for task in tasks) for status in TASK_STATUSES}
    return {
        'user': {'id': user.id, 'name': user.name, 'email': user.email},
        'statistics': {
            'total_tasks': len(tasks),
            'done': counts['done'],
            'pending': counts['pending'],
            'in_progress': counts['in_progress'],
            'cancelled': counts['cancelled'],
            'overdue': sum(task.is_overdue(now) for task in tasks),
            'high_priority': sum(task.priority <= HIGH_PRIORITY_MAX for task in tasks),
            'completion_rate': _completion_rate(counts['done'], len(tasks)),
        },
    }
