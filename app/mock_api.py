"""Mock user API used to exercise the ETL pipeline end to end.

Serves the JSON payload from data/api_payload.json at /api/users. The payload
path can be overridden with the API_PAYLOAD env var.
"""

import json
import os
from pathlib import Path

from flask import Flask, jsonify

app = Flask(__name__)

PAYLOAD_PATH = Path(
    os.environ.get("API_PAYLOAD", str(Path(__file__).resolve().parent / "data" / "api_payload.json"))
)


@app.route("/api/users")
def get_users():
    with open(PAYLOAD_PATH, "r", encoding="utf-8") as f:
        data = json.load(f)
    return jsonify(data)


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("API_PORT", "5000")))
