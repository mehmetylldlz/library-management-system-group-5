"""Thin database helper around psycopg2 (one connection per request)."""
import os

import psycopg2
import psycopg2.extras
from flask import g


class DBError(Exception):
    """Raised when PostgreSQL rejects a statement (constraint, trigger, ...)."""


def _connect():
    return psycopg2.connect(
        host=os.environ.get("DB_HOST", "localhost"),
        port=int(os.environ.get("DB_PORT", "5432")),
        dbname=os.environ.get("DB_NAME", "library"),
        user=os.environ.get("DB_USER", "library"),
        password=os.environ.get("DB_PASSWORD", "library"),
    )


def get_db():
    if "db" not in g:
        g.db = _connect()
    return g.db


def close_db(_exc=None):
    conn = g.pop("db", None)
    if conn is not None:
        conn.close()


def _message(exc):
    diag = getattr(exc, "diag", None)
    msg = getattr(diag, "message_primary", None) if diag else None
    return msg or str(exc).strip().splitlines()[0]


def query(sql, params=(), one=False):
    """Run a SELECT and return a list of dict rows (or a single row)."""
    conn = get_db()
    try:
        with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            cur.execute(sql, params)
            rows = cur.fetchall() if cur.description else []
        conn.commit()
    except psycopg2.Error as exc:
        conn.rollback()
        raise DBError(_message(exc)) from exc
    if one:
        return rows[0] if rows else None
    return rows


def execute(sql, params=()):
    """Run INSERT / UPDATE / DELETE and commit.

    Returns the first returned row when the statement has a RETURNING clause.
    Raises DBError with PostgreSQL's message if the statement is rejected.
    """
    conn = get_db()
    try:
        with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            cur.execute(sql, params)
            row = cur.fetchone() if cur.description else None
        conn.commit()
        return row
    except psycopg2.Error as exc:
        conn.rollback()
        raise DBError(_message(exc)) from exc
