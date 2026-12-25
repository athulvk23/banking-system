import re
import sqlite3

import bcrypt

from database import connect
from utils import log_login


def register_user(name, email, password):
    """Create an account. Returns (ok, message)."""
    name, email = name.strip(), email.strip().lower()
    if not name:
        return False, "Enter your name."
    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
        return False, "Enter a valid email address."
    if len(password) < 8:
        return False, "Password must be at least 8 characters."
    if len(password.encode()) > 72:
        return False, "Password is too long (72 bytes at most)."
    hashed = bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()
    try:
        with connect() as conn:
            conn.execute("INSERT INTO users (name, email, password) VALUES (?, ?, ?)", (name, email, hashed))
    except sqlite3.IntegrityError:
        return False, "An account with that email already exists."
    return True, "Registration successful. You can log in now."


def login_user(email, password):
    """Return the user's id, or None if the details are wrong."""
    email = email.strip().lower()
    with connect() as conn:
        row = conn.execute("SELECT id, password FROM users WHERE lower(email) = ?", (email,)).fetchone()
    ok = False
    if row and row[1]:
        stored = row[1] if isinstance(row[1], bytes) else row[1].encode()
        try:
            ok = bcrypt.checkpw(password.encode(), stored)
        except ValueError:  # not a bcrypt hash, or the password is too long
            ok = False
    log_login(email, ok)
    return row[0] if ok else None


def get_user_name(user_id):
    with connect() as conn:
        row = conn.execute("SELECT name FROM users WHERE id = ?", (user_id,)).fetchone()
    return row[0] if row else ""
