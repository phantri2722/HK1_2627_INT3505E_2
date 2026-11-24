from datetime import datetime, timezone

from flask import Flask

from sunset import deprecate_at

app = Flask(__name__)
V1_SUNSET = datetime(2026, 12, 31, 23, 59, 59, tzinfo=timezone.utc)


@app.get("/api/v1/users/<int:user_id>")
@deprecate_at(V1_SUNSET, replacement="/api/v2/users/1")
def get_v1(user_id):
    if user_id != 1:
        return {"error": "User not found"}, 404
    return {"id": user_id, "full_name": "Văn Nguyễn"}


@app.get("/api/v2/users/<int:user_id>")
def get_v2(user_id):
    if user_id != 1:
        return {"error": "User not found"}, 404
    return {"id": user_id, "first_name": "Văn", "last_name": "Nguyễn"}


if __name__ == "__main__":
    app.run(port=5000)