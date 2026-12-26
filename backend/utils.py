"""Ошибки, проверки данных, роли и пагинация."""
from functools import wraps

from flask import jsonify, request
from flask_jwt_extended import get_jwt_identity, verify_jwt_in_request

from models import User, db


class ApiError(Exception):
    def __init__(self, status, code, message, fields=None):
        super().__init__(message)
        self.status, self.code, self.message, self.fields = status, code, message, fields


def error(status, code, message, fields=None):
    body = {"code": code, "message": message}
    if fields:
        body["fields"] = fields
    return jsonify(error=body), status


def body():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        raise ApiError(400, "VALIDATION_ERROR", "Ожидается JSON-объект")
    return data


def check(fields):
    """Если есть ошибки по полям, прервать запрос."""
    if fields:
        raise ApiError(400, "VALIDATION_ERROR", "Проверьте поля", fields)


def text(data, key, errors, max_len=100):
    value = data.get(key)
    if not isinstance(value, str) or not 0 < len(value.strip()) <= max_len:
        errors[key] = f"Обязательное поле, до {max_len} символов"
        return ""
    return value.strip()


def current_user():
    verify_jwt_in_request()
    user = db.session.get(User, int(get_jwt_identity()))
    if not user:
        raise ApiError(401, "UNAUTHORIZED", "Войдите заново")
    return user


def admin_required(view):
    @wraps(view)
    def wrapper(*args, **kwargs):
        if current_user().role != "admin":
            raise ApiError(403, "FORBIDDEN", "Только для администратора")
        return view(*args, **kwargs)
    return wrapper


def paginate(query):
    page = max(request.args.get("page", 1, type=int), 1)
    result = query.paginate(page=page, per_page=10, error_out=False)
    return jsonify(data=[item.to_dict() for item in result.items],
                   meta={"page": page, "perPage": 10, "total": result.total})
