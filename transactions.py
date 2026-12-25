"""Deposits, withdrawals and corrections. The balance always matches the history."""
import math

from database import connect


class TransactionError(ValueError):
    """The request cannot be carried out; the message is safe to show."""


def _clean_amount(amount):
    amount = float(amount)
    if not math.isfinite(amount) or round(amount, 2) <= 0:
        raise TransactionError("Amount must be more than zero.")
    return round(amount, 2)


def _signed(kind, amount):
    return amount if kind == "deposit" else -amount


def _change_balance(conn, user_id, change):
    row = conn.execute("SELECT balance FROM users WHERE id = ?", (user_id,)).fetchone()
    if row is None:
        raise TransactionError("Account not found.")
    balance = round(row[0] + change, 2)
    if balance < 0:
        raise TransactionError("Insufficient balance.")
    conn.execute("UPDATE users SET balance = ? WHERE id = ?", (balance, user_id))
    return balance


def _record(user_id, kind, amount):
    amount = _clean_amount(amount)
    with connect() as conn:
        balance = _change_balance(conn, user_id, _signed(kind, amount))
        conn.execute("INSERT INTO transactions (user_id, type, amount) VALUES (?, ?, ?)", (user_id, kind, amount))
    return balance


def deposit(user_id, amount):
    return _record(user_id, "deposit", amount)


def withdraw(user_id, amount):
    return _record(user_id, "withdraw", amount)


def get_balance(user_id):
    with connect() as conn:
        row = conn.execute("SELECT balance FROM users WHERE id = ?", (user_id,)).fetchone()
    return row[0] if row else 0


def _find(conn, user_id, transaction_id):
    row = conn.execute(
        "SELECT type, amount FROM transactions WHERE id = ? AND user_id = ?", (transaction_id, user_id)
    ).fetchone()
    if row is None:
        raise TransactionError(f"You have no transaction with ID {transaction_id}.")
    return row


def delete_transaction(user_id, transaction_id):
    """Remove one of the user's transactions and undo its effect on the balance."""
    with connect() as conn:
        kind, amount = _find(conn, user_id, transaction_id)
        balance = _change_balance(conn, user_id, -_signed(kind, amount))
        conn.execute("DELETE FROM transactions WHERE id = ?", (transaction_id,))
    return balance


def modify_transaction(user_id, transaction_id, new_amount):
    """Correct the amount of one of the user's transactions and adjust the balance."""
    new_amount = _clean_amount(new_amount)
    with connect() as conn:
        kind, amount = _find(conn, user_id, transaction_id)
        balance = _change_balance(conn, user_id, _signed(kind, new_amount) - _signed(kind, amount))
        conn.execute("UPDATE transactions SET amount = ? WHERE id = ?", (new_amount, transaction_id))
    return balance


SORTS = {
    "Date ↓": "timestamp DESC, id DESC",
    "Date ↑": "timestamp ASC, id ASC",
    "Amount ↓": "amount DESC, id DESC",
    "Amount ↑": "amount ASC, id ASC",
}


def get_transaction_history(user_id, kind=None, min_amount=None, max_amount=None,
                            start_date=None, end_date=None, sort="Date ↓"):
    """Rows of (id, type, amount, timestamp). Dates are YYYY-MM-DD and inclusive."""
    query = "SELECT id, type, amount, timestamp FROM transactions WHERE user_id = ?"
    params = [user_id]
    for clause, value in (
        ("type = ?", kind),
        ("amount >= ?", min_amount),
        ("amount <= ?", max_amount),
        ("date(timestamp) >= ?", start_date),
        ("date(timestamp) <= ?", end_date),
    ):
        if value not in (None, ""):
            query += f" AND {clause}"
            params.append(value)
    query += f" ORDER BY {SORTS.get(sort, SORTS['Date ↓'])}"
    with connect() as conn:
        return conn.execute(query, params).fetchall()
