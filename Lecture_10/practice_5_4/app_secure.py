import os

import jwt
from flask import Flask, request
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from flask_talisman import Talisman

app = Flask(__name__)
jwt_secret = os.environ["JWT_SECRET"]

# Allow localhost HTTP for this lab while adding security headers.
Talisman(app, force_https=False)

# Give each client IP its own counter.
limiter = Limiter(get_remote_address, app=app, storage_uri="memory://")


@app.post("/items")
@limiter.limit("5 per minute")
def create_item():
    scheme, _, token = request.headers.get("Authorization", "").partition(" ")
    if scheme.lower() != "bearer" or not token:
        return {"error": "Bearer token required"}, 401

    try:
        jwt.decode(
            token,
            jwt_secret,
            algorithms=["HS256"],
            options={"require": ["sub", "exp"]},
        )
    except jwt.InvalidTokenError:
        return {"error": "Invalid or expired token"}, 401

    body = request.get_json(silent=True)
    name = body.get("name") if isinstance(body, dict) else None
    if not isinstance(name, str) or not 1 <= len(name.strip()) <= 64:
        return {"error": "name must contain 1 to 64 characters"}, 400

    return {"id": 42, "name": name.strip()}, 201