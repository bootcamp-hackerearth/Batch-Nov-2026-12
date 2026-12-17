from functools import wraps
from flask import request, jsonify


def admin_required(func):
    @wraps(func)
    def wrapper(*args, **kwargs):

        role = request.headers.get("User-Role")

        if role != "admin":
            return jsonify({
                "error": "Admin access required"
            }), 403

        return func(*args, **kwargs)

    return wrapper