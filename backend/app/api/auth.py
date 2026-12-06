"""Authentication endpoints: register, login, token refresh, profile."""
from flask import Blueprint, jsonify
from flask_jwt_extended import (
    create_access_token,
    create_refresh_token,
    get_jwt_identity,
    jwt_required,
)

from ..extensions import db
from ..models import User
from ..schemas import LoginSchema, RegisterSchema
from ..utils.errors import ApiError
from . import current_user, json_body

bp = Blueprint("auth", __name__)


def _tokens_for(user):
    identity = str(user.id)
    return {
        "access_token": create_access_token(identity=identity),
        "refresh_token": create_refresh_token(identity=identity),
        "user": user.to_dict(),
    }


@bp.post("/register")
def register():
    data = RegisterSchema().load(json_body())
    email = data["email"].lower().strip()

    if User.query.filter_by(email=email).first():
        raise ApiError("email already registered", status_code=409)

    user = User(email=email)
    user.set_password(data["password"])
    db.session.add(user)
    db.session.commit()

    return jsonify(_tokens_for(user)), 201


@bp.post("/login")
def login():
    data = LoginSchema().load(json_body())
    email = data["email"].lower().strip()

    user = User.query.filter_by(email=email).first()
    if user is None or not user.check_password(data["password"]):
        raise ApiError("invalid email or password", status_code=401)

    return jsonify(_tokens_for(user)), 200


@bp.post("/refresh")
@jwt_required(refresh=True)
def refresh():
    identity = get_jwt_identity()
    return jsonify({"access_token": create_access_token(identity=identity)}), 200


@bp.get("/me")
@jwt_required()
def me():
    return jsonify(current_user().to_dict()), 200
