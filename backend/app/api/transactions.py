"""CRUD + CSV import/export endpoints for transactions."""
import csv
import io
from datetime import datetime
from decimal import Decimal, InvalidOperation

from flask import Blueprint, Response, jsonify, request
from flask_jwt_extended import jwt_required

from ..extensions import db
from ..models import Category, Transaction
from ..models.transaction import TRANSACTION_TYPES
from ..schemas import TransactionSchema, TransactionUpdateSchema
from ..utils.errors import ApiError
from . import current_user, json_body

bp = Blueprint("transactions", __name__)

CSV_COLUMNS = ["date", "type", "amount", "category", "description"]


def _owned_transaction_or_404(user, tx_id):
    tx = Transaction.query.filter_by(id=tx_id, user_id=user.id).first()
    if tx is None:
        raise ApiError("transaction not found", status_code=404)
    return tx


def _validate_category(user, category_id):
    if category_id is None:
        return None
    category = Category.query.filter_by(id=category_id, user_id=user.id).first()
    if category is None:
        raise ApiError("category not found", status_code=404)
    return category


@bp.get("")
@jwt_required()
def list_transactions():
    """List transactions with optional filters and simple pagination."""
    user = current_user()
    query = Transaction.query.filter_by(user_id=user.id)

    tx_type = request.args.get("type")
    if tx_type in TRANSACTION_TYPES:
        query = query.filter(Transaction.type == tx_type)

    category_id = request.args.get("category_id", type=int)
    if category_id is not None:
        query = query.filter(Transaction.category_id == category_id)

    start = _parse_date_arg("start")
    end = _parse_date_arg("end")
    if start:
        query = query.filter(Transaction.occurred_on >= start)
    if end:
        query = query.filter(Transaction.occurred_on <= end)

    page = max(request.args.get("page", 1, type=int), 1)
    per_page = min(max(request.args.get("per_page", 50, type=int), 1), 200)

    pagination = query.order_by(
        Transaction.occurred_on.desc(), Transaction.id.desc()
    ).paginate(page=page, per_page=per_page, error_out=False)

    return jsonify(
        {
            "items": [t.to_dict() for t in pagination.items],
            "page": pagination.page,
            "per_page": per_page,
            "total": pagination.total,
            "pages": pagination.pages,
        }
    ), 200


@bp.post("")
@jwt_required()
def create_transaction():
    user = current_user()
    data = TransactionSchema().load(json_body())
    _validate_category(user, data.get("category_id"))

    tx = Transaction(user_id=user.id, **data)
    db.session.add(tx)
    db.session.commit()
    return jsonify(tx.to_dict()), 201


@bp.get("/<int:tx_id>")
@jwt_required()
def get_transaction(tx_id):
    user = current_user()
    return jsonify(_owned_transaction_or_404(user, tx_id).to_dict()), 200


@bp.put("/<int:tx_id>")
@jwt_required()
def update_transaction(tx_id):
    user = current_user()
    tx = _owned_transaction_or_404(user, tx_id)
    data = TransactionUpdateSchema().load(json_body())

    if "category_id" in data:
        _validate_category(user, data["category_id"])

    for field, value in data.items():
        setattr(tx, field, value)

    db.session.commit()
    return jsonify(tx.to_dict()), 200


@bp.delete("/<int:tx_id>")
@jwt_required()
def delete_transaction(tx_id):
    user = current_user()
    tx = _owned_transaction_or_404(user, tx_id)
    db.session.delete(tx)
    db.session.commit()
    return "", 204


@bp.get("/export")
@jwt_required()
def export_csv():
    """Stream the user's transactions as a CSV download."""
    user = current_user()
    rows = (
        Transaction.query.filter_by(user_id=user.id)
        .order_by(Transaction.occurred_on.asc())
        .all()
    )

    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=CSV_COLUMNS)
    writer.writeheader()
    for tx in rows:
        writer.writerow(
            {
                "date": tx.occurred_on.isoformat(),
                "type": tx.type,
                "amount": f"{tx.amount:.2f}",
                "category": tx.category.name if tx.category else "",
                "description": tx.description or "",
            }
        )

    return Response(
        buffer.getvalue(),
        mimetype="text/csv",
        headers={"Content-Disposition": "attachment; filename=transactions.csv"},
    )


@bp.post("/import")
@jwt_required()
def import_csv():
    """Bulk-create transactions from an uploaded CSV file.

    Expected columns: date, type, amount, category, description.
    Unknown categories are created on the fly for the user.
    """
    user = current_user()
    upload = request.files.get("file")
    if upload is None:
        raise ApiError("no file uploaded (field 'file')", status_code=400)

    try:
        text = upload.read().decode("utf-8-sig")
    except UnicodeDecodeError:
        raise ApiError("file must be UTF-8 encoded", status_code=400)

    reader = csv.DictReader(io.StringIO(text))
    if reader.fieldnames is None:
        raise ApiError("empty CSV file", status_code=400)

    normalized = {name.strip().lower(): name for name in reader.fieldnames}
    for required in ("date", "type", "amount"):
        if required not in normalized:
            raise ApiError(f"missing required column: {required}", status_code=400)

    category_cache = {c.name.lower(): c for c in user.categories}
    created = 0
    errors = []

    for line_no, raw in enumerate(reader, start=2):
        try:
            tx = _row_to_transaction(user, raw, normalized, category_cache)
        except ApiError as err:
            errors.append({"line": line_no, "error": err.message})
            continue
        db.session.add(tx)
        created += 1

    db.session.commit()
    status = 201 if created else 400
    return jsonify({"created": created, "errors": errors}), status


def _row_to_transaction(user, raw, cols, category_cache):
    def cell(key):
        return (raw.get(cols[key], "") or "").strip() if key in cols else ""

    try:
        occurred_on = datetime.strptime(cell("date"), "%Y-%m-%d").date()
    except ValueError:
        raise ApiError("invalid date (expected YYYY-MM-DD)")

    tx_type = cell("type").lower()
    if tx_type not in TRANSACTION_TYPES:
        raise ApiError("type must be 'income' or 'expense'")

    try:
        amount = Decimal(cell("amount"))
    except (InvalidOperation, ValueError):
        raise ApiError("invalid amount")
    if amount <= 0:
        raise ApiError("amount must be positive")

    category = None
    category_name = cell("category")
    if category_name:
        category = category_cache.get(category_name.lower())
        if category is None:
            category = Category(
                user_id=user.id,
                name=category_name,
                kind=tx_type,
            )
            db.session.add(category)
            db.session.flush()
            category_cache[category_name.lower()] = category

    return Transaction(
        user_id=user.id,
        occurred_on=occurred_on,
        type=tx_type,
        amount=amount,
        description=cell("description") or None,
        category_id=category.id if category else None,
    )


def _parse_date_arg(name):
    value = request.args.get(name)
    if not value:
        return None
    try:
        return datetime.strptime(value, "%Y-%m-%d").date()
    except ValueError:
        raise ApiError(f"invalid {name} date (expected YYYY-MM-DD)", status_code=400)
