"""Read-only analytics endpoints that power the dashboard charts."""
from datetime import date

from flask import Blueprint, jsonify, request
from flask_jwt_extended import jwt_required
from sqlalchemy import func

from ..extensions import db
from ..models import Budget, Category, Transaction
from ..utils.errors import ApiError
from . import current_user

bp = Blueprint("reports", __name__)


def _money(value):
    return round(float(value or 0), 2)


@bp.get("/summary")
@jwt_required()
def summary():
    """Total income, expense and net, optionally scoped to a month."""
    user = current_user()
    query = Transaction.query.filter_by(user_id=user.id)
    year = request.args.get("year", type=int)
    month = request.args.get("month", type=int)
    if year is not None:
        query = query.filter(func.extract("year", Transaction.occurred_on) == year)
    if month is not None:
        query = query.filter(func.extract("month", Transaction.occurred_on) == month)

    totals = dict(
        query.with_entities(
            Transaction.type, func.sum(Transaction.amount)
        ).group_by(Transaction.type)
    )
    income = _money(totals.get("income"))
    expense = _money(totals.get("expense"))
    return jsonify(
        {
            "income": income,
            "expense": expense,
            "net": round(income - expense, 2),
        }
    ), 200


@bp.get("/by-category")
@jwt_required()
def by_category():
    """Expense (default) or income totals grouped by category."""
    user = current_user()
    tx_type = request.args.get("type", "expense")
    if tx_type not in ("income", "expense"):
        raise ApiError("type must be 'income' or 'expense'", status_code=400)

    query = (
        db.session.query(
            Category.name,
            Category.color,
            func.sum(Transaction.amount),
        )
        .join(Transaction, Transaction.category_id == Category.id)
        .filter(Transaction.user_id == user.id, Transaction.type == tx_type)
    )

    year = request.args.get("year", type=int)
    month = request.args.get("month", type=int)
    if year is not None:
        query = query.filter(func.extract("year", Transaction.occurred_on) == year)
    if month is not None:
        query = query.filter(func.extract("month", Transaction.occurred_on) == month)

    rows = query.group_by(Category.id, Category.name, Category.color).all()
    result = [
        {"category": name, "color": color, "total": _money(total)}
        for name, color, total in rows
    ]
    result.sort(key=lambda r: r["total"], reverse=True)
    return jsonify(result), 200


@bp.get("/monthly-trend")
@jwt_required()
def monthly_trend():
    """Income/expense totals per month for the requested year (default current)."""
    user = current_user()
    year = request.args.get("year", default=date.today().year, type=int)

    month_col = func.extract("month", Transaction.occurred_on)
    rows = (
        db.session.query(
            month_col,
            Transaction.type,
            func.sum(Transaction.amount),
        )
        .filter(
            Transaction.user_id == user.id,
            func.extract("year", Transaction.occurred_on) == year,
        )
        .group_by(month_col, Transaction.type)
        .all()
    )

    buckets = {
        m: {"month": m, "income": 0.0, "expense": 0.0} for m in range(1, 13)
    }
    for month, tx_type, total in rows:
        buckets[int(month)][tx_type] = _money(total)

    trend = list(buckets.values())
    for row in trend:
        row["net"] = round(row["income"] - row["expense"], 2)
    return jsonify({"year": year, "months": trend}), 200


@bp.get("/budget-status")
@jwt_required()
def budget_status():
    """Compare each budget against actual spend for its month."""
    user = current_user()
    year = request.args.get("year", default=date.today().year, type=int)
    month = request.args.get("month", default=date.today().month, type=int)

    budgets = Budget.query.filter_by(
        user_id=user.id, year=year, month=month
    ).all()

    spend_rows = (
        db.session.query(Transaction.category_id, func.sum(Transaction.amount))
        .filter(
            Transaction.user_id == user.id,
            Transaction.type == "expense",
            func.extract("year", Transaction.occurred_on) == year,
            func.extract("month", Transaction.occurred_on) == month,
        )
        .group_by(Transaction.category_id)
        .all()
    )
    spend = {cat_id: _money(total) for cat_id, total in spend_rows}

    result = []
    for budget in budgets:
        spent = spend.get(budget.category_id, 0.0)
        limit = _money(budget.amount)
        result.append(
            {
                "category_id": budget.category_id,
                "category": budget.category.name if budget.category else None,
                "limit": limit,
                "spent": spent,
                "remaining": round(limit - spent, 2),
                "pct_used": round((spent / limit * 100) if limit else 0, 1),
                "over_budget": spent > limit,
            }
        )
    result.sort(key=lambda r: r["pct_used"], reverse=True)
    return jsonify({"year": year, "month": month, "budgets": result}), 200
