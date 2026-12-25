import csv
import tkinter as tk

import pytest

import chatbot
import main
from auth import login_user, register_user
from database import connect, init_db
from export import export_csv, export_pdf
from transactions import (TransactionError, delete_transaction, deposit, get_balance,
                          get_transaction_history, modify_transaction, withdraw)


@pytest.fixture(autouse=True)
def database(tmp_path, monkeypatch):
    monkeypatch.setenv("BANK_DB", str(tmp_path / "test.db"))
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    init_db()


@pytest.fixture
def user():
    assert register_user("Asha", "asha@example.com", "correct-horse")[0]
    return login_user("asha@example.com", "correct-horse")


def test_register_and_login(user):
    assert user
    assert login_user(" ASHA@example.com ", "correct-horse") == user
    assert login_user("asha@example.com", "wrong") is None
    assert login_user("nobody@example.com", "x") is None


@pytest.mark.parametrize("name,email,password", [
    ("", "a@b.co", "longenough"), ("A", "nope", "longenough"), ("A", "a@b.co", "short"),
    ("A", "a@b.co", "x" * 73), ("A", "ASHA@example.com", "longenough")])
def test_bad_registrations(user, name, email, password):
    assert register_user(name, email, password)[0] is False


def test_passwords_are_hashed(user):
    with connect() as conn:
        assert conn.execute("SELECT password FROM users").fetchone()[0].startswith("$2")


def test_login_survives_a_row_that_is_not_bcrypt():
    with connect() as conn:
        conn.execute("INSERT INTO users (name, email, password) VALUES ('x', 'x@y.zz', 'plain')")
    assert login_user("x@y.zz", "plain") is None


def test_money_moves(user):
    assert deposit(user, 100.10) == 100.10
    assert withdraw(user, 0.20) == 99.90
    with pytest.raises(TransactionError, match="Insufficient"):
        withdraw(user, 100)
    assert get_balance(user) == 99.90
    assert len(get_transaction_history(user)) == 2


@pytest.mark.parametrize("amount", [0, -5, 0.001, float("nan"), float("inf")])
def test_invalid_amounts(user, amount):
    with pytest.raises(TransactionError):
        deposit(user, amount)
    assert get_balance(user) == 0


def test_corrections_keep_the_balance_in_step(user):
    deposit(user, 100)
    withdraw(user, 30)
    withdrawal, first = [row[0] for row in get_transaction_history(user)]
    assert modify_transaction(user, withdrawal, 50) == 50
    with pytest.raises(TransactionError):
        delete_transaction(user, first)  # would leave a negative balance
    assert delete_transaction(user, withdrawal) == 100


def test_users_cannot_touch_each_other(user):
    deposit(user, 100)
    register_user("Ben", "ben@example.com", "another-pass")
    other = login_user("ben@example.com", "another-pass")
    number = get_transaction_history(user)[0][0]
    for action in (lambda: delete_transaction(other, number), lambda: modify_transaction(other, number, 1)):
        with pytest.raises(TransactionError):
            action()
    assert get_balance(user) == 100


def test_filters_and_sorting(user):
    for amount in (10, 30, 20):
        deposit(user, amount)
    withdraw(user, 5)
    with connect() as conn:
        conn.execute("UPDATE transactions SET timestamp = '2026-01-31 23:00:00' WHERE amount = 10")
    amounts = lambda **f: [row[2] for row in get_transaction_history(user, **f)]
    assert amounts(kind="deposit", sort="Amount ↑") == [10, 20, 30]
    assert amounts(min_amount=6, max_amount=25, sort="Amount ↓") == [20, 10]
    assert amounts(start_date="2026-01-31", end_date="2026-01-31") == [10]  # end date is inclusive


def test_exports(user, tmp_path):
    for amount in range(1, 81):
        deposit(user, amount)
    rows = get_transaction_history(user)
    with open(export_csv(rows, tmp_path / "t.csv"), encoding="utf-8", newline="") as f:
        assert len(list(csv.reader(f))) == 81
    assert export_pdf(rows, tmp_path / "t.pdf").read_bytes().startswith(b"%PDF")


def test_offline_assistant():
    for question, (_keywords, answer) in chatbot.FAQ.items():
        assert chatbot.chatbot_response(question) == answer
    assert "offline" in chatbot.chatbot_response("What is the weather?")
    assert "offline" in chatbot.chatbot_response("Which records are stored?")  # "rd" only as a whole word


def test_interface_end_to_end(monkeypatch):
    errors = []
    monkeypatch.setattr(main.messagebox, "showinfo", lambda *a, **k: None)
    monkeypatch.setattr(main.messagebox, "showerror", lambda *a, **k: errors.append(a[1]))
    monkeypatch.setattr(main.messagebox, "askyesno", lambda *a, **k: True)
    monkeypatch.setattr(main.simpledialog, "askfloat", lambda *a, **k: 200.0)
    try:
        app = main.BankingApp()
    except tk.TclError as error:
        pytest.skip(f"no display: {error}")
    try:
        app.report_callback_exception = lambda *exc: errors.append(repr(exc))
        for entry, text in ((app.reg_name, "Asha"), (app.reg_email, "asha@example.com"), (app.reg_password, "correct-horse")):
            entry.insert(0, text)
        app.register()
        app.login_password.insert(0, "correct-horse")
        app.log_in()
        app.amount.insert(0, "1,500")
        app.move_money(main.deposit)
        assert app.balance.get() == "₹1,500.00"
        app.tree.selection_set(app.tree.get_children()[0])
        app.edit_selected()
        assert app.balance.get() == "₹200.00"
        app.tree.selection_set(app.tree.get_children()[0])
        app.delete_selected()
        assert app.balance.get() == "₹0.00"
        assert errors == []
        app.amount.insert(0, "abc")
        app.move_money(main.withdraw)
        assert errors == ["Enter a valid amount."]
        app.log_out()
        app.update()
        assert app.user_id is None
    finally:
        app.destroy()
