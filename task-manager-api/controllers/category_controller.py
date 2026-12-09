from flask import jsonify, request

from models.category import Category


def list_categories():
    return jsonify(Category.list_with_task_counts()), 200


def create_category():
    return jsonify(Category.create(request.get_json(silent=True)).to_dict()), 201


def update_category(category_id):
    category = Category.get_or_404(category_id).update(request.get_json(silent=True))
    return jsonify(category.to_dict()), 200


def delete_category(category_id):
    Category.get_or_404(category_id).delete()
    return jsonify({'message': 'Categoria deletada'}), 200
