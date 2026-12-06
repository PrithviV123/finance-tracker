def _budget(client, auth, category_id, **overrides):
    payload = {
        "category_id": category_id,
        "year": 2026,
        "month": 1,
        "amount": 500,
    }
    payload.update(overrides)
    return client.post("/api/budgets", json=payload, headers=auth)


def test_create_budget(client, auth, make_category):
    cat = make_category()
    resp = _budget(client, auth, cat["id"])
    assert resp.status_code == 201
    body = resp.get_json()
    assert body["amount"] == 500
    assert body["month"] == 1


def test_create_budget_unknown_category(client, auth):
    resp = _budget(client, auth, 999)
    assert resp.status_code == 404


def test_create_budget_rejects_bad_month(client, auth, make_category):
    cat = make_category()
    resp = _budget(client, auth, cat["id"], month=13)
    assert resp.status_code == 422


def test_duplicate_budget_conflicts(client, auth, make_category):
    cat = make_category()
    _budget(client, auth, cat["id"])
    resp = _budget(client, auth, cat["id"])
    assert resp.status_code == 409


def test_list_budgets_filtered(client, auth, make_category):
    cat = make_category()
    _budget(client, auth, cat["id"], month=1)
    _budget(client, auth, cat["id"], month=2)
    resp = client.get("/api/budgets?year=2026&month=2", headers=auth)
    assert resp.status_code == 200
    body = resp.get_json()
    assert len(body) == 1
    assert body[0]["month"] == 2


def test_update_budget(client, auth, make_category):
    cat = make_category()
    budget_id = _budget(client, auth, cat["id"]).get_json()["id"]
    resp = client.put(
        f"/api/budgets/{budget_id}", json={"amount": 750}, headers=auth
    )
    assert resp.status_code == 200
    assert resp.get_json()["amount"] == 750


def test_delete_budget(client, auth, make_category):
    cat = make_category()
    budget_id = _budget(client, auth, cat["id"]).get_json()["id"]
    assert client.delete(f"/api/budgets/{budget_id}", headers=auth).status_code == 204


def test_delete_missing_budget(client, auth):
    assert client.delete("/api/budgets/999", headers=auth).status_code == 404
