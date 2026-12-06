def _seed(client, auth, make_category):
    food = make_category(name="Food", kind="expense")
    rent = make_category(name="Rent", kind="expense", color="#ef4444")
    salary = make_category(name="Salary", kind="income", color="#14b8a6")

    def tx(amount, type_, cat, when):
        client.post(
            "/api/transactions",
            json={
                "amount": amount,
                "type": type_,
                "category_id": cat["id"],
                "occurred_on": when,
            },
            headers=auth,
        )

    tx(3000, "income", salary, "2026-01-01")
    tx(3000, "income", salary, "2026-02-01")
    tx(1200, "expense", rent, "2026-01-03")
    tx(1200, "expense", rent, "2026-02-03")
    tx(200, "expense", food, "2026-01-10")
    tx(150, "expense", food, "2026-01-20")
    tx(300, "expense", food, "2026-02-10")
    return {"food": food, "rent": rent, "salary": salary}


def test_summary_all_time(client, auth, make_category):
    _seed(client, auth, make_category)
    resp = client.get("/api/reports/summary", headers=auth)
    assert resp.status_code == 200
    body = resp.get_json()
    assert body["income"] == 6000.0
    assert body["expense"] == 3050.0
    assert body["net"] == 2950.0


def test_summary_scoped_to_month(client, auth, make_category):
    _seed(client, auth, make_category)
    resp = client.get("/api/reports/summary?year=2026&month=1", headers=auth)
    body = resp.get_json()
    assert body["income"] == 3000.0
    assert body["expense"] == 1550.0


def test_by_category_expense(client, auth, make_category):
    _seed(client, auth, make_category)
    resp = client.get("/api/reports/by-category?type=expense", headers=auth)
    assert resp.status_code == 200
    data = resp.get_json()
    totals = {row["category"]: row["total"] for row in data}
    assert totals["Rent"] == 2400.0
    assert totals["Food"] == 650.0
    # Sorted descending by total.
    assert data[0]["total"] >= data[-1]["total"]


def test_by_category_income(client, auth, make_category):
    _seed(client, auth, make_category)
    resp = client.get("/api/reports/by-category?type=income", headers=auth)
    data = resp.get_json()
    assert data[0]["category"] == "Salary"
    assert data[0]["total"] == 6000.0


def test_by_category_rejects_bad_type(client, auth):
    resp = client.get("/api/reports/by-category?type=foo", headers=auth)
    assert resp.status_code == 400


def test_monthly_trend(client, auth, make_category):
    _seed(client, auth, make_category)
    resp = client.get("/api/reports/monthly-trend?year=2026", headers=auth)
    assert resp.status_code == 200
    body = resp.get_json()
    assert body["year"] == 2026
    assert len(body["months"]) == 12

    jan = next(m for m in body["months"] if m["month"] == 1)
    assert jan["income"] == 3000.0
    assert jan["expense"] == 1550.0
    assert jan["net"] == 1450.0


def test_budget_status(client, auth, make_category):
    cats = _seed(client, auth, make_category)
    client.post(
        "/api/budgets",
        json={
            "category_id": cats["food"]["id"],
            "year": 2026,
            "month": 1,
            "amount": 300,
        },
        headers=auth,
    )
    resp = client.get(
        "/api/reports/budget-status?year=2026&month=1", headers=auth
    )
    assert resp.status_code == 200
    body = resp.get_json()
    assert len(body["budgets"]) == 1
    row = body["budgets"][0]
    assert row["category"] == "Food"
    assert row["limit"] == 300.0
    assert row["spent"] == 350.0  # 200 + 150
    assert row["remaining"] == -50.0
    assert row["over_budget"] is True


def test_reports_require_auth(client):
    assert client.get("/api/reports/summary").status_code == 401
