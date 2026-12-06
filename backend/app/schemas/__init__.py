"""Marshmallow schemas used to validate incoming request payloads."""
from marshmallow import Schema, ValidationError, fields, validate, validates_schema

from ..models.category import CATEGORY_KINDS
from ..models.transaction import TRANSACTION_TYPES


class RegisterSchema(Schema):
    email = fields.Email(required=True)
    password = fields.String(required=True, validate=validate.Length(min=8, max=128))


class LoginSchema(Schema):
    email = fields.Email(required=True)
    password = fields.String(required=True, validate=validate.Length(min=1))


class CategorySchema(Schema):
    name = fields.String(required=True, validate=validate.Length(min=1, max=80))
    kind = fields.String(
        load_default="expense", validate=validate.OneOf(CATEGORY_KINDS)
    )
    color = fields.String(
        load_default="#6366f1",
        validate=validate.Regexp(r"^#(?:[0-9a-fA-F]{3}|[0-9a-fA-F]{6})$"),
    )


class CategoryUpdateSchema(CategorySchema):
    name = fields.String(validate=validate.Length(min=1, max=80))
    kind = fields.String(validate=validate.OneOf(CATEGORY_KINDS))


class TransactionSchema(Schema):
    amount = fields.Decimal(
        required=True, as_string=False, places=2,
        validate=validate.Range(min=0, min_inclusive=False),
    )
    type = fields.String(required=True, validate=validate.OneOf(TRANSACTION_TYPES))
    description = fields.String(
        load_default=None, allow_none=True, validate=validate.Length(max=255)
    )
    occurred_on = fields.Date(required=True)
    category_id = fields.Integer(load_default=None, allow_none=True)


class TransactionUpdateSchema(Schema):
    amount = fields.Decimal(
        as_string=False, places=2,
        validate=validate.Range(min=0, min_inclusive=False),
    )
    type = fields.String(validate=validate.OneOf(TRANSACTION_TYPES))
    description = fields.String(allow_none=True, validate=validate.Length(max=255))
    occurred_on = fields.Date()
    category_id = fields.Integer(allow_none=True)


class BudgetSchema(Schema):
    category_id = fields.Integer(required=True)
    year = fields.Integer(required=True, validate=validate.Range(min=1970, max=2100))
    month = fields.Integer(required=True, validate=validate.Range(min=1, max=12))
    amount = fields.Decimal(
        required=True, as_string=False, places=2,
        validate=validate.Range(min=0, min_inclusive=False),
    )


class BudgetUpdateSchema(Schema):
    amount = fields.Decimal(
        required=True, as_string=False, places=2,
        validate=validate.Range(min=0, min_inclusive=False),
    )


__all__ = [
    "RegisterSchema",
    "LoginSchema",
    "CategorySchema",
    "CategoryUpdateSchema",
    "TransactionSchema",
    "TransactionUpdateSchema",
    "BudgetSchema",
    "BudgetUpdateSchema",
    "ValidationError",
    "validates_schema",
]
