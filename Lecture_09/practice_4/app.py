from flask import Flask, jsonify, request

from gateway import choose_version

app = Flask(__name__)


def create_order_v1(account_id):
    return {"account_id": account_id, "status": "accepted"}


def create_order_v2(account_id):
    return {"order": {"account_id": account_id, "status": "accepted"}}


@app.post("/orders")
def create_order():
    body = request.get_json(silent=True)
    account_id = body.get("account_id") if isinstance(body, dict) else None

    if not isinstance(account_id, str) or not account_id.strip():
        return {"error": "account_id must be a nonempty string"}, 400

    version = choose_version(account_id, request.headers.get("X-Cohort", ""))

    if version == "v2":
        response = jsonify(create_order_v2(account_id))
        response.status_code = 201
    else:
        response = jsonify(create_order_v1(account_id))

    response.headers["X-Order-Handler"] = version
    return response


if __name__ == "__main__":
    app.run(port=5000)