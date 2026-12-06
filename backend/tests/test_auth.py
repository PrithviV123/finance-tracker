from tests.conftest import register


def test_health(client):
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.get_json() == {"status": "ok"}


def test_register_returns_tokens(client):
    resp = register(client)
    assert resp.status_code == 201
    body = resp.get_json()
    assert "access_token" in body
    assert "refresh_token" in body
    assert body["user"]["email"] == "user@example.com"


def test_register_normalizes_email(client):
    resp = register(client, email="MixedCase@Example.com")
    assert resp.status_code == 201
    assert resp.get_json()["user"]["email"] == "mixedcase@example.com"


def test_register_duplicate_email_conflicts(client):
    register(client)
    resp = register(client)
    assert resp.status_code == 409


def test_register_rejects_short_password(client):
    resp = client.post(
        "/api/auth/register", json={"email": "a@b.com", "password": "short"}
    )
    assert resp.status_code == 422


def test_register_rejects_invalid_email(client):
    resp = client.post(
        "/api/auth/register", json={"email": "not-an-email", "password": "password123"}
    )
    assert resp.status_code == 422


def test_login_success(client):
    register(client)
    resp = client.post(
        "/api/auth/login",
        json={"email": "user@example.com", "password": "password123"},
    )
    assert resp.status_code == 200
    assert "access_token" in resp.get_json()


def test_login_wrong_password(client):
    register(client)
    resp = client.post(
        "/api/auth/login",
        json={"email": "user@example.com", "password": "wrong"},
    )
    assert resp.status_code == 401


def test_login_unknown_user(client):
    resp = client.post(
        "/api/auth/login",
        json={"email": "nobody@example.com", "password": "password123"},
    )
    assert resp.status_code == 401


def test_me_requires_token(client):
    assert client.get("/api/auth/me").status_code == 401


def test_me_returns_profile(client, auth):
    resp = client.get("/api/auth/me", headers=auth)
    assert resp.status_code == 200
    assert resp.get_json()["email"] == "user@example.com"


def test_refresh_issues_new_access_token(client):
    body = register(client).get_json()
    resp = client.post(
        "/api/auth/refresh",
        headers={"Authorization": f"Bearer {body['refresh_token']}"},
    )
    assert resp.status_code == 200
    assert "access_token" in resp.get_json()


def test_invalid_token_rejected(client):
    resp = client.get(
        "/api/auth/me", headers={"Authorization": "Bearer not.a.jwt"}
    )
    assert resp.status_code == 401


def test_missing_json_body(client):
    resp = client.post("/api/auth/login", data="plain", content_type="text/plain")
    assert resp.status_code == 400
