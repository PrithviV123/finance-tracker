"""Shared pytest fixtures: app, client, and an authenticated client helper."""
import pytest

from app import create_app
from app.extensions import db as _db


@pytest.fixture()
def app():
    app = create_app("testing")
    with app.app_context():
        _db.create_all()
        yield app
        _db.session.remove()
        _db.drop_all()


@pytest.fixture()
def client(app):
    return app.test_client()


@pytest.fixture()
def db(app):
    return _db


def register(client, email="user@example.com", password="password123"):
    return client.post(
        "/api/auth/register", json={"email": email, "password": password}
    )


def auth_header(client, email="user@example.com", password="password123"):
    """Register a fresh user and return an Authorization header for them."""
    resp = register(client, email=email, password=password)
    token = resp.get_json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture()
def auth(client):
    return auth_header(client)


@pytest.fixture()
def make_category(client, auth):
    def _make(name="Groceries", kind="expense", color="#22c55e"):
        resp = client.post(
            "/api/categories",
            json={"name": name, "kind": kind, "color": color},
            headers=auth,
        )
        assert resp.status_code == 201, resp.get_json()
        return resp.get_json()

    return _make
