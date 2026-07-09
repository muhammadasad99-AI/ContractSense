"""
auth.py
Handles user registration, login, password hashing, and role checks.
"""

import re
import bcrypt
import database as db


def _hash_password(password: str) -> bytes:
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt())


def _verify_password(password: str, password_hash: bytes) -> bool:
    try:
        return bcrypt.checkpw(password.encode("utf-8"), password_hash)
    except Exception:
        return False


def _is_valid_email(email: str) -> bool:
    return re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", email) is not None


def register_user(username, email, password, full_name, role="user"):
    """Returns (success: bool, message: str)."""
    username = username.strip()
    email = email.strip().lower()

    if not username or not email or not password:
        return False, "All fields are required."
    if len(password) < 6:
        return False, "Password must be at least 6 characters."
    if not _is_valid_email(email):
        return False, "Please enter a valid email address."
    if db.get_user_by_username(username):
        return False, "Username already exists."
    if db.get_user_by_email(email):
        return False, "An account with this email already exists."

    password_hash = _hash_password(password)
    db.create_user(username, email, password_hash, full_name, role)
    return True, "Account created successfully. You can now log in."


def login_user(username, password):
    """Returns (success: bool, user_dict_or_message)."""
    user = db.get_user_by_username(username.strip())
    if not user:
        return False, "Invalid username or password."
    if not user["is_active"]:
        return False, "This account has been deactivated. Contact an administrator."
    if not _verify_password(password, user["password_hash"]):
        return False, "Invalid username or password."
    return True, user


def is_admin(user: dict) -> bool:
    return bool(user) and user.get("role") == "admin"


def ensure_default_admin():
    """
    Creates a default admin account on first run so the admin panel is reachable
    without a separate provisioning step. Credentials are printed to logs only once.
    """
    if db.get_user_by_username("admin") is None:
        password_hash = _hash_password("Admin@123")
        db.create_user("admin", "muhammad.asadafridi99@gmail.com", password_hash, "System Administrator", role="admin")


def change_password(user_id: int, current_password: str, new_password: str):
    """Verifies the current password before allowing a change. Returns (success, message)."""
    with db.get_conn() as conn:
        row = conn.execute("SELECT password_hash FROM users WHERE id = ?", (user_id,)).fetchone()

    if not row:
        return False, "User not found."
    if not _verify_password(current_password, row["password_hash"]):
        return False, "Current password is incorrect."
    if len(new_password) < 6:
        return False, "New password must be at least 6 characters."
    if new_password == current_password:
        return False, "New password must be different from the current password."

    new_hash = _hash_password(new_password)
    db.update_password(user_id, new_hash)
    return True, "Password updated successfully."