from tests.conftest import auth_header


def test_list_empty(client, auth):
    resp = client.get("/api/categories", headers=auth)
    assert resp.status_code == 200
    assert resp.get_json() == []


def test_create_category(client, auth):
    resp = client.post(
        "/api/categories",
        json={"name": "Rent", "kind": "expense", "color": "#ef4444"},
        headers=auth,
    )
    assert resp.status_code == 201
    body = resp.get_json()
    assert body["name"] == "Rent"
    assert body["kind"] == "expense"
    assert body["color"] == "#ef4444"


def test_create_category_defaults(client, auth):
    resp = client.post("/api/categories", json={"name": "Misc"}, headers=auth)
    assert resp.status_code == 201
    assert resp.get_json()["kind"] == "expense"


def test_create_rejects_bad_kind(client, auth):
    resp = client.post(
        "/api/categories", json={"name": "X", "kind": "weird"}, headers=auth
    )
    assert resp.status_code == 422


def test_create_rejects_bad_color(client, auth):
    resp = client.post(
        "/api/categories", json={"name": "X", "color": "red"}, headers=auth
    )
    assert resp.status_code == 422


def test_duplicate_name_conflicts(client, auth):
    client.post("/api/categories", json={"name": "Food"}, headers=auth)
    resp = client.post("/api/categories", json={"name": "Food"}, headers=auth)
    assert resp.status_code == 409


def test_update_category(client, auth, make_category):
    cat = make_category(name="Food")
    resp = client.put(
        f"/api/categories/{cat['id']}",
        json={"name": "Dining", "color": "#f59e0b"},
        headers=auth,
    )
    assert resp.status_code == 200
    assert resp.get_json()["name"] == "Dining"


def test_update_missing_category(client, auth):
    resp = client.put("/api/categories/999", json={"name": "X"}, headers=auth)
    assert resp.status_code == 404


def test_delete_category(client, auth, make_category):
    cat = make_category()
    resp = client.delete(f"/api/categories/{cat['id']}", headers=auth)
    assert resp.status_code == 204
    assert client.get("/api/categories", headers=auth).get_json() == []


def test_categories_isolated_per_user(client, make_category):
    # User A owns a category.
    header_a = auth_header(client, email="a@example.com")
    client.post("/api/categories", json={"name": "A-only"}, headers=header_a)

    # User B cannot see or mutate it.
    header_b = auth_header(client, email="b@example.com")
    assert client.get("/api/categories", headers=header_b).get_json() == []

    a_cat_id = client.get("/api/categories", headers=header_a).get_json()[0]["id"]
    assert client.delete(
        f"/api/categories/{a_cat_id}", headers=header_b
    ).status_code == 404
