import os
from contextlib import contextmanager

import mysql.connector
from flask import g
from werkzeug.security import generate_password_hash


@contextmanager
def cursor():
    if "db" not in g:
        g.db = mysql.connector.connect(
            host=os.environ.get("DB_HOST", "localhost"),
            port=int(os.environ.get("DB_PORT", 3306)),
            user=os.environ["DB_USER"],
            password=os.environ["DB_PASSWORD"],
            database=os.environ["DB_NAME"],
        )
    with g.db.cursor(dictionary=True) as cur:
        yield cur


def select(query, params=()):
    with cursor() as cur:
        cur.execute(query, params)
        return cur.fetchall()


def update(query, params=()):
    with cursor() as cur:
        cur.execute(query, params)
        return cur.rowcount


def insert(query, params=()):
    with cursor() as cur:
        cur.execute(query, params)
        return cur.lastrowid


def create_account(username, password, role):
    return insert("INSERT INTO login (username, password, usertype) VALUES (%s, %s, %s)",
                  (username, generate_password_hash(password), role))


def finish_request(response):
    if "db" in g and response.status_code < 400:
        g.db.commit()
        g.pop("pending_upload", None)
    return response


def close_connection(error=None):
    pending_upload = g.pop("pending_upload", None)
    if pending_upload is not None:
        pending_upload.unlink(missing_ok=True)
    connection = g.pop("db", None)
    if connection is not None:
        connection.close()
