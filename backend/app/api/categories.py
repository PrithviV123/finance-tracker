"""CRUD endpoints for per-user categories."""
from flask import Blueprint, jsonify
from flask_jwt_extended import jwt_required
from sqlalchemy.exc import IntegrityError

from ..extensions import db
from ..models import Category
from ..schemas import CategorySchema, CategoryUpdateSchema
from ..utils.errors import ApiError
from . import current_user, json_body

bp = Blueprint("categories", __name__)


def _owned_category_or_404(user, category_id):
    category = Category.query.filter_by(id=category_id, user_id=user.id).first()
    if category is None:
        raise ApiError("category not found", status_code=404)
    return category


@bp.get("")
@jwt_required()
def list_categories():
    user = current_user()
    rows = (
        Category.query.filter_by(user_id=user.id)
        .order_by(Category.name.asc())
        .all()
    )
    return jsonify([c.to_dict() for c in rows]), 200


@bp.post("")
@jwt_required()
def create_category():
    user = current_user()
    data = CategorySchema().load(json_body())

    category = Category(user_id=user.id, **data)
    db.session.add(category)
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        raise ApiError("a category with that name already exists", status_code=409)

    return jsonify(category.to_dict()), 201


@bp.put("/<int:category_id>")
@jwt_required()
def update_category(category_id):
    user = current_user()
    category = _owned_category_or_404(user, category_id)
    data = CategoryUpdateSchema().load(json_body())

    for field, value in data.items():
        setattr(category, field, value)

    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        raise ApiError("a category with that name already exists", status_code=409)

    return jsonify(category.to_dict()), 200


@bp.delete("/<int:category_id>")
@jwt_required()
def delete_category(category_id):
    user = current_user()
    category = _owned_category_or_404(user, category_id)
    db.session.delete(category)
    db.session.commit()
    return "", 204
