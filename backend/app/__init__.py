"""Application factory for the Personal Finance Tracker API."""
from flask import Flask, jsonify

from .config import get_config
from .extensions import bcrypt, cors, db, jwt, migrate


def create_app(config_name=None):
    app = Flask(__name__)
    app.config.from_object(get_config(config_name)())

    _init_extensions(app)
    _register_blueprints(app)
    _register_error_handlers(app)
    _register_jwt_handlers(app)

    from .commands import register_commands

    register_commands(app)

    @app.get("/health")
    def health():
        return {"status": "ok"}

    return app


def _init_extensions(app):
    db.init_app(app)
    migrate.init_app(app, db)
    jwt.init_app(app)
    bcrypt.init_app(app)
    cors.init_app(
        app,
        resources={r"/api/*": {"origins": app.config.get("CORS_ORIGINS", "*")}},
        supports_credentials=True,
    )

    # Import models so Alembic / create_all sees them.
    from . import models  # noqa: F401


def _register_blueprints(app):
    from .api.auth import bp as auth_bp
    from .api.budgets import bp as budgets_bp
    from .api.categories import bp as categories_bp
    from .api.reports import bp as reports_bp
    from .api.transactions import bp as transactions_bp

    app.register_blueprint(auth_bp, url_prefix="/api/auth")
    app.register_blueprint(categories_bp, url_prefix="/api/categories")
    app.register_blueprint(transactions_bp, url_prefix="/api/transactions")
    app.register_blueprint(budgets_bp, url_prefix="/api/budgets")
    app.register_blueprint(reports_bp, url_prefix="/api/reports")


def _register_error_handlers(app):
    from marshmallow import ValidationError

    from .utils.errors import ApiError

    @app.errorhandler(ApiError)
    def handle_api_error(err):
        return jsonify({"error": err.message}), err.status_code

    @app.errorhandler(ValidationError)
    def handle_validation_error(err):
        return jsonify({"error": "validation_error", "fields": err.messages}), 422

    @app.errorhandler(404)
    def handle_404(_err):
        return jsonify({"error": "not_found"}), 404

    @app.errorhandler(405)
    def handle_405(_err):
        return jsonify({"error": "method_not_allowed"}), 405


def _register_jwt_handlers(app):
    @jwt.expired_token_loader
    def expired(_header, _payload):
        return jsonify({"error": "token_expired"}), 401

    @jwt.invalid_token_loader
    def invalid(_reason):
        return jsonify({"error": "invalid_token"}), 401

    @jwt.unauthorized_loader
    def missing(_reason):
        return jsonify({"error": "authorization_required"}), 401
