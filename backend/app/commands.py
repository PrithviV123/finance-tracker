"""Flask CLI commands: `flask init-db` and `flask seed-demo`."""
import random
from datetime import date, timedelta

import click
from flask import current_app
from flask.cli import with_appcontext

from .extensions import db
from .models import Budget, Category, Transaction, User

DEMO_EMAIL = "demo@example.com"
DEMO_PASSWORD = "demo1234"

_EXPENSE_CATEGORIES = [
    ("Groceries", "#22c55e"),
    ("Rent", "#ef4444"),
    ("Dining", "#f59e0b"),
    ("Transport", "#3b82f6"),
    ("Utilities", "#8b5cf6"),
    ("Entertainment", "#ec4899"),
]
_INCOME_CATEGORIES = [("Salary", "#14b8a6"), ("Freelance", "#64748b")]


def register_commands(app):
    app.cli.add_command(init_db)
    app.cli.add_command(seed_demo)


@click.command("init-db")
@with_appcontext
def init_db():
    """Create all database tables."""
    db.create_all()
    click.echo("Database tables created.")


@click.command("seed-demo")
@with_appcontext
def seed_demo():
    """Create a demo user with ~6 months of realistic transactions."""
    db.create_all()

    if User.query.filter_by(email=DEMO_EMAIL).first():
        click.echo(f"Demo user {DEMO_EMAIL} already exists; skipping.")
        return

    rng = random.Random(42)
    user = User(email=DEMO_EMAIL)
    user.set_password(DEMO_PASSWORD)
    db.session.add(user)
    db.session.flush()

    expense_cats = _make_categories(user, _EXPENSE_CATEGORIES, "expense")
    income_cats = _make_categories(user, _INCOME_CATEGORIES, "income")
    db.session.flush()

    _seed_transactions(user, expense_cats, income_cats, rng)
    _seed_budgets(user, expense_cats)

    db.session.commit()
    click.echo(
        f"Seeded demo account -> email: {DEMO_EMAIL}  password: {DEMO_PASSWORD}"
    )


def _make_categories(user, specs, kind):
    cats = {}
    for name, color in specs:
        cat = Category(user_id=user.id, name=name, kind=kind, color=color)
        db.session.add(cat)
        cats[name] = cat
    return cats


def _seed_transactions(user, expense_cats, income_cats, rng):
    today = date.today()
    start = (today.replace(day=1) - timedelta(days=150)).replace(day=1)

    cursor = start
    while cursor <= today:
        # Monthly salary on the 1st.
        db.session.add(
            Transaction(
                user_id=user.id,
                category_id=income_cats["Salary"].id,
                amount=4200,
                type="income",
                description="Monthly salary",
                occurred_on=cursor,
            )
        )
        # Rent on the 3rd.
        db.session.add(
            Transaction(
                user_id=user.id,
                category_id=expense_cats["Rent"].id,
                amount=1500,
                type="expense",
                description="Apartment rent",
                occurred_on=cursor.replace(day=3),
            )
        )
        # Random everyday expenses throughout the month.
        for _ in range(rng.randint(18, 28)):
            name = rng.choice(
                ["Groceries", "Dining", "Transport", "Utilities", "Entertainment"]
            )
            day = rng.randint(1, 28)
            amount = {
                "Groceries": rng.uniform(15, 90),
                "Dining": rng.uniform(8, 60),
                "Transport": rng.uniform(3, 40),
                "Utilities": rng.uniform(40, 160),
                "Entertainment": rng.uniform(10, 70),
            }[name]
            when = cursor.replace(day=day)
            if when > today:
                continue
            db.session.add(
                Transaction(
                    user_id=user.id,
                    category_id=expense_cats[name].id,
                    amount=round(amount, 2),
                    type="expense",
                    description=name,
                    occurred_on=when,
                )
            )
        cursor = (cursor + timedelta(days=32)).replace(day=1)


def _seed_budgets(user, expense_cats):
    today = date.today()
    limits = {
        "Groceries": 450,
        "Dining": 300,
        "Transport": 200,
        "Utilities": 250,
        "Entertainment": 150,
        "Rent": 1500,
    }
    for name, limit in limits.items():
        db.session.add(
            Budget(
                user_id=user.id,
                category_id=expense_cats[name].id,
                year=today.year,
                month=today.month,
                amount=limit,
            )
        )
