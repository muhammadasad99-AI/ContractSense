"""
database.py
SQLite persistence layer: users, documents, analyses, risk_findings, system_logs.
Kept as plain functions (no ORM) for transparency and easy grading review.
"""

import sqlite3
import os
import json
import datetime as dt
from contextlib import contextmanager

from config import DB_PATH

os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)


@contextmanager
def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db():
    """Create all tables if they do not already exist. Safe to call every app start."""
    with get_conn() as conn:
        c = conn.cursor()

        c.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password_hash BLOB NOT NULL,
            full_name TEXT,
            role TEXT NOT NULL DEFAULT 'user',
            created_at TEXT NOT NULL,
            is_active INTEGER NOT NULL DEFAULT 1
        );
        """)

        c.execute("""
        CREATE TABLE IF NOT EXISTS documents (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            filename TEXT NOT NULL,
            file_type TEXT NOT NULL,
            raw_text TEXT NOT NULL,
            uploaded_at TEXT NOT NULL,
            FOREIGN KEY (user_id) REFERENCES users(id)
        );
        """)

        c.execute("""
        CREATE TABLE IF NOT EXISTS analyses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            document_id INTEGER NOT NULL,
            contract_type TEXT,
            parties TEXT,
            effective_date TEXT,
            expiry_date TEXT,
            payment_terms TEXT,
            renewal_clause TEXT,
            confidentiality_clause TEXT,
            termination_clause TEXT,
            responsibilities TEXT,
            executive_summary TEXT,
            key_obligations TEXT,
            important_dates TEXT,
            recommended_actions TEXT,
            overall_risk_score REAL,
            analyzed_at TEXT NOT NULL,
            FOREIGN KEY (document_id) REFERENCES documents(id)
        );
        """)

        c.execute("""
        CREATE TABLE IF NOT EXISTS risk_findings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            analysis_id INTEGER NOT NULL,
            risk_type TEXT NOT NULL,
            description TEXT NOT NULL,
            severity TEXT NOT NULL,
            confidence REAL NOT NULL,
            explanation TEXT NOT NULL,
            FOREIGN KEY (analysis_id) REFERENCES analyses(id)
        );
        """)

        c.execute("""
        CREATE TABLE IF NOT EXISTS system_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            action TEXT NOT NULL,
            details TEXT,
            timestamp TEXT NOT NULL
        );
        """)

        conn.commit()


# ---------------------------------------------------------------------------
# Users
# ---------------------------------------------------------------------------

def create_user(username, email, password_hash, full_name, role="user"):
    with get_conn() as conn:
        conn.execute(
            """INSERT INTO users (username, email, password_hash, full_name, role, created_at)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (username, email, password_hash, full_name, role, dt.datetime.utcnow().isoformat()),
        )


def get_user_by_username(username):
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM users WHERE username = ?", (username,)).fetchone()
        return dict(row) if row else None


def get_user_by_email(email):
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
        return dict(row) if row else None


def get_all_users():
    with get_conn() as conn:
        rows = conn.execute("SELECT id, username, email, full_name, role, created_at, is_active FROM users").fetchall()
        return [dict(r) for r in rows]


def set_user_active(user_id, is_active: bool):
    with get_conn() as conn:
        conn.execute("UPDATE users SET is_active = ? WHERE id = ?", (int(is_active), user_id))


def set_user_role(user_id, role):
    with get_conn() as conn:
        conn.execute("UPDATE users SET role = ? WHERE id = ?", (role, user_id))


def update_password(user_id, password_hash):
    with get_conn() as conn:
        conn.execute("UPDATE users SET password_hash = ? WHERE id = ?", (password_hash, user_id))


# ---------------------------------------------------------------------------
# Documents
# ---------------------------------------------------------------------------

def save_document(user_id, filename, file_type, raw_text):
    with get_conn() as conn:
        cur = conn.execute(
            """INSERT INTO documents (user_id, filename, file_type, raw_text, uploaded_at)
               VALUES (?, ?, ?, ?, ?)""",
            (user_id, filename, file_type, raw_text, dt.datetime.utcnow().isoformat()),
        )
        return cur.lastrowid


def get_documents_for_user(user_id):
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT * FROM documents WHERE user_id = ? ORDER BY uploaded_at DESC", (user_id,)
        ).fetchall()
        return [dict(r) for r in rows]


def get_all_documents():
    with get_conn() as conn:
        rows = conn.execute("""
            SELECT documents.*, users.username FROM documents
            JOIN users ON documents.user_id = users.id
            ORDER BY uploaded_at DESC
        """).fetchall()
        return [dict(r) for r in rows]


def get_document(document_id):
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM documents WHERE id = ?", (document_id,)).fetchone()
        return dict(row) if row else None


# ---------------------------------------------------------------------------
# Analyses
# ---------------------------------------------------------------------------

def save_analysis(document_id, extraction: dict, summary: dict, overall_risk_score: float):
    with get_conn() as conn:
        cur = conn.execute("""
            INSERT INTO analyses (
                document_id, contract_type, parties, effective_date, expiry_date,
                payment_terms, renewal_clause, confidentiality_clause, termination_clause,
                responsibilities, executive_summary, key_obligations, important_dates,
                recommended_actions, overall_risk_score, analyzed_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            document_id,
            extraction.get("contract_type", ""),
            json.dumps(extraction.get("parties", [])),
            extraction.get("effective_date", ""),
            extraction.get("expiry_date", ""),
            extraction.get("payment_terms", ""),
            extraction.get("renewal_clause", ""),
            extraction.get("confidentiality_clause", ""),
            extraction.get("termination_clause", ""),
            json.dumps(extraction.get("responsibilities", [])),
            summary.get("executive_summary", ""),
            json.dumps(summary.get("key_obligations", [])),
            json.dumps(summary.get("important_dates", [])),
            json.dumps(summary.get("recommended_actions", [])),
            overall_risk_score,
            dt.datetime.utcnow().isoformat(),
        ))
        return cur.lastrowid


def save_risk_findings(analysis_id, findings: list):
    with get_conn() as conn:
        for f in findings:
            conn.execute("""
                INSERT INTO risk_findings (analysis_id, risk_type, description, severity, confidence, explanation)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (
                analysis_id,
                f.get("risk_type", "Unspecified"),
                f.get("description", ""),
                f.get("severity", "Low"),
                float(f.get("confidence", 0.5)),
                f.get("explanation", ""),
            ))


def get_analysis_for_document(document_id):
    with get_conn() as conn:
        row = conn.execute(
            "SELECT * FROM analyses WHERE document_id = ? ORDER BY analyzed_at DESC LIMIT 1",
            (document_id,)
        ).fetchone()
        if not row:
            return None
        analysis = dict(row)
        findings = conn.execute(
            "SELECT * FROM risk_findings WHERE analysis_id = ?", (analysis["id"],)
        ).fetchall()
        analysis["findings"] = [dict(f) for f in findings]
        return analysis


def get_all_analyses():
    with get_conn() as conn:
        rows = conn.execute("""
            SELECT analyses.*, documents.filename, documents.user_id
            FROM analyses JOIN documents ON analyses.document_id = documents.id
            ORDER BY analyzed_at DESC
        """).fetchall()
        return [dict(r) for r in rows]


def get_all_risk_findings():
    with get_conn() as conn:
        rows = conn.execute("SELECT * FROM risk_findings").fetchall()
        return [dict(r) for r in rows]


# ---------------------------------------------------------------------------
# Logs
# ---------------------------------------------------------------------------

def log_action(user_id, action, details=""):
    with get_conn() as conn:
        conn.execute(
            "INSERT INTO system_logs (user_id, action, details, timestamp) VALUES (?, ?, ?, ?)",
            (user_id, action, details, dt.datetime.utcnow().isoformat()),
        )


def get_logs(limit=200):
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT * FROM system_logs ORDER BY timestamp DESC LIMIT ?", (limit,)
        ).fetchall()
        return [dict(r) for r in rows]