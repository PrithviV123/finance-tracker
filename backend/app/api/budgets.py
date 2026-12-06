"""CRUD endpoints for monthly per-category budgets."""
from flask import Blueprint, jsonify, request
from flask_jwt_extended import jwt_required
from sqlalchemy.exc import IntegrityError

from ..extensions import db
from ..models import Budget, Category
from ..schemas import BudgetSchema, BudgetUpdateSchema
from ..utils.errors import ApiError
from . import current_user, json_body

bp = Blueprint("budgets", __name__)


def _owned_budget_or_404(user, budget_id):
    budget = Budget.query.filter_by(id=budget_id, user_id=user.id).first()
    if budget is None:
        raise ApiError("budget not found", status_code=404)
    return budget


@bp.get("")
@jwt_required()
def list_budgets():
    user = current_user()
    query = Budget.query.filter_by(user_id=user.id)

    year = request.args.get("year", type=int)
    month = request.args.get("month", type=int)
    if year is not None:
        query = query.filter(Budget.year == year)
    if month is not None:
        query = query.filter(Budget.month == month)

    rows = query.order_by(Budget.year.desc(), Budget.month.desc()).all()
    return jsonify([b.to_dict() for b in rows]), 200


@bp.post("")
@jwt_required()
def create_budget():
    user = current_user()
    data = BudgetSchema().load(json_body())

    category = Category.query.filter_by(
        id=data["category_id"], user_id=user.id
    ).first()
    if category is None:
        raise ApiError("category not found", status_code=404)

    budget = Budget(user_id=user.id, **data)
    db.session.add(budget)
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        raise ApiError(
            "a budget already exists for that category and month", status_code=409
        )

    return jsonify(budget.to_dict()), 201


@bp.put("/<int:budget_id>")
@jwt_required()
def update_budget(budget_id):
    user = current_user()
    budget = _owned_budget_or_404(user, budget_id)
    data = BudgetUpdateSchema().load(json_body())
    budget.amount = data["amount"]
    db.session.commit()
    return jsonify(budget.to_dict()), 200


@bp.delete("/<int:budget_id>")
@jwt_required()
def delete_budget(budget_id):
    user = current_user()
    budget = _owned_budget_or_404(user, budget_id)
    db.session.delete(budget)
    db.session.commit()
    return "", 204
