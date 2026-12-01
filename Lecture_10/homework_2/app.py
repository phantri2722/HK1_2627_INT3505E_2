import os
import sqlite3
from contextlib import closing
from datetime import datetime, timedelta, timezone
from functools import wraps
from hmac import compare_digest
from pathlib import Path

import jwt
from flask import Flask, g, request
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from flask_talisman import Talisman

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 16 * 1024

JWT_SECRET = os.environ["JWT_SECRET"]
LAB_PASSWORD = os.environ["LAB_PASSWORD"]
LAB_USERNAME = "student"
DATABASE = Path(__file__).with_name("items.db")

# Keep localhost HTTP usable for the curl checks.
Talisman(app, force_https=False)
limiter = Limiter(
    key_func=get_remote_address,
    app=app,
    storage_uri="memory://",
)


def init_db():
    with closing(sqlite3.connect(DATABASE)) as db, db:
        db.execute("""
            CREATE TABLE IF NOT EXISTS items (
                id INTEGER PRIMARY KEY,
                name TEXT NOT NULL
            )
        """)


def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(DATABASE)
        g.db.row_factory = sqlite3.Row
    return g.db


@app.teardown_appcontext
def close_db(error):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def jwt_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        scheme, _, token = request.headers.get("Authorization", "").partition(" ")
        if scheme.lower() != "bearer" or not token:
            return {"error": "Bearer token required"}, 401

        try:
            claims = jwt.decode(
                token,
                JWT_SECRET,
                algorithms=["HS256"],
                options={"require": ["sub", "exp"]},
            )
        except jwt.InvalidTokenError:
            return {"error": "Invalid or expired token"}, 401

        if claims["sub"] != LAB_USERNAME:
            return {"error": "Invalid token subject"}, 401

        return view(*args, **kwargs)

    return wrapped


def validated_name():
    body = request.get_json(silent=True)
    if not isinstance(body, dict) or set(body) != {"name"}:
        return None

    name = body["name"]
    if not isinstance(name, str):
        return None

    name = name.strip()
    return name if 1 <= len(name) <= 64 else None


@app.post("/login")
@limiter.limit("5 per minute")
def login():
    body = request.get_json(silent=True)
    if not isinstance(body, dict):
        return {"error": "Expected a JSON object"}, 400

    username = body.get("username")
    password = body.get("password")
    if not isinstance(username, str) or not isinstance(password, str):
        return {"error": "username and password must be strings"}, 400

    if username != LAB_USERNAME or not compare_digest(
        password.encode("utf-8"), LAB_PASSWORD.encode("utf-8")
    ):
        return {"error": "Invalid credentials"}, 401

    token = jwt.encode(
        {
            "sub": LAB_USERNAME,
            "exp": datetime.now(timezone.utc) + timedelta(minutes=15),
        },
        JWT_SECRET,
        algorithm="HS256",
    )
    return {"access_token": token}, 200


@app.post("/items")
@limiter.limit("5 per minute")
@jwt_required
def create_item():
    name = validated_name()
    if name is None:
        return {"error": "Provide only a name of 1 to 64 characters"}, 400

    db = get_db()
    with db:
        cursor = db.execute("INSERT INTO items (name) VALUES (?)", (name,))
    return {"id": cursor.lastrowid, "name": name}, 201


@app.get("/items")
@jwt_required
def list_items():
    rows = get_db().execute("SELECT id, name FROM items ORDER BY id").fetchall()
    return {"items": [dict(row) for row in rows]}


@app.get("/items/<int:item_id>")
@jwt_required
def read_item(item_id):
    row = get_db().execute(
        "SELECT id, name FROM items WHERE id = ?", (item_id,)
    ).fetchone()
    if row is None:
        return {"error": "Item not found"}, 404
    return dict(row)


@app.put("/items/<int:item_id>")
@jwt_required
def update_item(item_id):
    name = validated_name()
    if name is None:
        return {"error": "Provide only a name of 1 to 64 characters"}, 400

    db = get_db()
    with db:
        cursor = db.execute(
            "UPDATE items SET name = ? WHERE id = ?", (name, item_id)
        )
    if cursor.rowcount == 0:
        return {"error": "Item not found"}, 404
    return {"id": item_id, "name": name}


@app.delete("/items/<int:item_id>")
@jwt_required
def delete_item(item_id):
    db = get_db()
    with db:
        cursor = db.execute("DELETE FROM items WHERE id = ?", (item_id,))
    if cursor.rowcount == 0:
        return {"error": "Item not found"}, 404
    return "", 204


if __name__ == "__main__":
    init_db()
    app.run(host="127.0.0.1", port=5000)