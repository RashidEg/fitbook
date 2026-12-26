"""Регистрация, вход, смена пароля."""
import re

import bcrypt
from flask import Blueprint, jsonify
from flask_jwt_extended import create_access_token

from models import User, db
from utils import ApiError, body, check, current_user, text

bp = Blueprint("auth", __name__, url_prefix="/api/auth")


def hash_password(password):
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()


def password_ok(password, user):
    return isinstance(password, str) and len(password.encode()) <= 72 and \
        bcrypt.checkpw(password.encode(), user.password_hash.encode())


def valid_password(value):
    # bcrypt учитывает не более 72 байт
    return isinstance(value, str) and len(value) >= 8 and len(value.encode()) <= 72


@bp.post("/register")
def register():
    data, errors = body(), {}
    name = text(data, "name", errors)
    email = text(data, "email", errors, 255).lower()
    if email and not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
        errors["email"] = "Неверный формат"
    if not valid_password(data.get("password")):
        errors["password"] = "От 8 символов"
    check(errors)
    if User.query.filter_by(email=email).first():
        raise ApiError(409, "CONFLICT", "Email уже занят", {"email": "Уже занят"})
    user = User(name=name, email=email, password_hash=hash_password(data["password"]))
    db.session.add(user)
    db.session.commit()
    return jsonify(data=user.to_dict()), 201


@bp.post("/login")
def login():
    data = body()
    user = User.query.filter_by(email=str(data.get("email", "")).strip().lower()).first()
    if not user or not password_ok(data.get("password"), user):
        raise ApiError(401, "UNAUTHORIZED", "Неверный email или пароль")
    return jsonify(token=create_access_token(identity=str(user.id)), data=user.to_dict())


@bp.get("/me")
def me():
    return jsonify(data=current_user().to_dict())


@bp.put("/password")
def change_password():
    user, data = current_user(), body()
    if not password_ok(data.get("old_password"), user):
        check({"old_password": "Неверный пароль"})
    if not valid_password(data.get("new_password")):
        check({"new_password": "От 8 символов"})
    user.password_hash = hash_password(data["new_password"])
    db.session.commit()
    return jsonify(data=user.to_dict())
