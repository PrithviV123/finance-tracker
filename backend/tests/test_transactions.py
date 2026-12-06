import io

from tests.conftest import auth_header


def _tx(client, auth, **overrides):
    payload = {
        "amount": 25.50,
        "type": "expense",
        "occurred_on": "2026-01-15",
        "description": "Lunch",
    }
    payload.update(overrides)
    return client.post("/api/transactions", json=payload, headers=auth)


def test_create_transaction(client, auth):
    resp = _tx(client, auth)
    assert resp.status_code == 201
    body = resp.get_json()
    assert body["amount"] == 25.5
    assert body["type"] == "expense"


def test_create_with_category(client, auth, make_category):
    cat = make_category()
    resp = _tx(client, auth, category_id=cat["id"])
    assert resp.status_code == 201
    assert resp.get_json()["category"] == "Groceries"


def test_create_rejects_foreign_category(client, make_category):
    header_a = auth_header(client, email="a@example.com")
    client.post("/api/categories", json={"name": "A"}, headers=header_a)
    a_cat_id = client.get("/api/categories", headers=header_a).get_json()[0]["id"]

    header_b = auth_header(client, email="b@example.com")
    resp = _tx(client, header_b, category_id=a_cat_id)
    assert resp.status_code == 404


def test_create_rejects_negative_amount(client, auth):
    resp = _tx(client, auth, amount=-5)
    assert resp.status_code == 422


def test_create_rejects_bad_type(client, auth):
    resp = _tx(client, auth, type="spending")
    assert resp.status_code == 422


def test_get_transaction(client, auth):
    tx_id = _tx(client, auth).get_json()["id"]
    resp = client.get(f"/api/transactions/{tx_id}", headers=auth)
    assert resp.status_code == 200
    assert resp.get_json()["id"] == tx_id


def test_update_transaction(client, auth):
    tx_id = _tx(client, auth).get_json()["id"]
    resp = client.put(
        f"/api/transactions/{tx_id}",
        json={"amount": 99.99, "description": "Updated"},
        headers=auth,
    )
    assert resp.status_code == 200
    assert resp.get_json()["amount"] == 99.99
    assert resp.get_json()["description"] == "Updated"


def test_delete_transaction(client, auth):
    tx_id = _tx(client, auth).get_json()["id"]
    assert client.delete(f"/api/transactions/{tx_id}", headers=auth).status_code == 204
    assert client.get(f"/api/transactions/{tx_id}", headers=auth).status_code == 404


def test_list_pagination_and_filter(client, auth, make_category):
    cat = make_category(name="Transport")
    for i in range(5):
        _tx(client, auth, amount=10 + i, occurred_on=f"2026-02-0{i + 1}")
    _tx(client, auth, type="income", amount=1000, occurred_on="2026-02-10")

    resp = client.get("/api/transactions?type=expense", headers=auth)
    assert resp.status_code == 200
    body = resp.get_json()
    assert body["total"] == 5
    assert all(item["type"] == "expense" for item in body["items"])

    paged = client.get(
        "/api/transactions?per_page=2&page=1", headers=auth
    ).get_json()
    assert len(paged["items"]) == 2
    assert paged["pages"] == 3


def test_list_date_range_filter(client, auth):
    _tx(client, auth, occurred_on="2026-01-01")
    _tx(client, auth, occurred_on="2026-03-01")
    resp = client.get(
        "/api/transactions?start=2026-02-01&end=2026-12-31", headers=auth
    )
    assert resp.get_json()["total"] == 1


def test_transactions_isolated_per_user(client):
    header_a = auth_header(client, email="a@example.com")
    _tx(client, header_a)
    header_b = auth_header(client, email="b@example.com")
    assert client.get("/api/transactions", headers=header_b).get_json()["total"] == 0


def test_export_csv(client, auth, make_category):
    cat = make_category()
    _tx(client, auth, category_id=cat["id"], amount=12.34, occurred_on="2026-01-15")
    resp = client.get("/api/transactions/export", headers=auth)
    assert resp.status_code == 200
    assert resp.mimetype == "text/csv"
    text = resp.get_data(as_text=True)
    assert "date,type,amount,category,description" in text
    assert "2026-01-15,expense,12.34,Groceries,Lunch" in text


def test_import_csv_creates_transactions_and_categories(client, auth):
    csv_data = (
        "date,type,amount,category,description\n"
        "2026-01-01,income,2000.00,Salary,January pay\n"
        "2026-01-05,expense,45.20,Groceries,Supermarket\n"
        "2026-01-06,expense,12.00,Groceries,Corner store\n"
    )
    resp = client.post(
        "/api/transactions/import",
        data={"file": (io.BytesIO(csv_data.encode()), "tx.csv")},
        content_type="multipart/form-data",
        headers=auth,
    )
    assert resp.status_code == 201
    body = resp.get_json()
    assert body["created"] == 3
    assert body["errors"] == []

    # Categories were auto-created (Salary, Groceries).
    cats = {c["name"] for c in client.get("/api/categories", headers=auth).get_json()}
    assert {"Salary", "Groceries"} <= cats


def test_import_csv_reports_row_errors(client, auth):
    csv_data = (
        "date,type,amount,category,description\n"
        "bad-date,expense,10,Food,x\n"
        "2026-01-01,expense,-5,Food,negative\n"
        "2026-01-02,expense,15,Food,ok\n"
    )
    resp = client.post(
        "/api/transactions/import",
        data={"file": (io.BytesIO(csv_data.encode()), "tx.csv")},
        content_type="multipart/form-data",
        headers=auth,
    )
    body = resp.get_json()
    assert body["created"] == 1
    assert len(body["errors"]) == 2


def test_import_rejects_missing_column(client, auth):
    csv_data = "date,amount\n2026-01-01,10\n"
    resp = client.post(
        "/api/transactions/import",
        data={"file": (io.BytesIO(csv_data.encode()), "tx.csv")},
        content_type="multipart/form-data",
        headers=auth,
    )
    assert resp.status_code == 400


def test_import_without_file(client, auth):
    resp = client.post(
        "/api/transactions/import",
        data={},
        content_type="multipart/form-data",
        headers=auth,
    )
    assert resp.status_code == 400
