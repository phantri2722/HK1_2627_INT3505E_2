from datetime import datetime, timezone
from email.utils import format_datetime
from functools import wraps

from flask import current_app, jsonify, make_response, request


def deprecate_at(sunset_date, replacement):
    sunset_header = format_datetime(sunset_date, usegmt=True)

    def decorate(view):
        @wraps(view)
        def wrapper(*args, **kwargs):
            current_app.logger.warning("Deprecated route called: %s", request.path)

            if datetime.now(timezone.utc) >= sunset_date:
                return jsonify(
                    error="gone",
                    sunset=sunset_header,
                    use_instead=replacement,
                ), 410

            response = make_response(view(*args, **kwargs))
            response.headers["Sunset"] = sunset_header
            response.headers["Deprecation"] = "true"
            response.headers["Link"] = f'<{replacement}>; rel="successor-version"'
            return response

        return wrapper

    return decorate