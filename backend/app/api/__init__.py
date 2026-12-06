"""Shared helpers for the API blueprints."""
from flask import request
from flask_jwt_extended import get_jwt_identity

from ..models import User
from ..utils.errors import ApiError


def current_user():
    """Return the User row for the JWT identity, or raise 401."""
    identity = get_jwt_identity()
    user = User.query.get(int(identity)) if identity is not None else None
    if user is None:
        raise ApiError("authorization_required", status_code=401)
    return user


def json_body():
    """Return the request JSON object, or raise a clean 400 if it is missing/wrong."""
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        raise ApiError("expected a JSON object body", status_code=400)
    return data
