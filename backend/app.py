"""Точка входа: flask --app app run"""
import os

import click
from dotenv import load_dotenv
from flask import Flask
from flask_cors import CORS
from flask_jwt_extended import JWTManager
from werkzeug.exceptions import HTTPException

import api
import auth
from models import User, db
from utils import ApiError, error

load_dotenv()


def create_app(config=None):
    app = Flask(__name__)
    app.config.update(
        SQLALCHEMY_DATABASE_URI=os.getenv("DATABASE_URL", "sqlite:///fitbook.db"),
        JWT_SECRET_KEY=os.getenv("JWT_SECRET_KEY"),
        JWT_ACCESS_TOKEN_EXPIRES=24 * 3600,
    )
    app.config.update(config or {})
    if not app.config["JWT_SECRET_KEY"]:
        raise RuntimeError("Задайте JWT_SECRET_KEY в файле .env")

    db.init_app(app)
    CORS(app, origins=os.getenv("CORS_ORIGIN", "http://localhost:5173"))
    jwt = JWTManager(app)
    jwt.unauthorized_loader(lambda _: error(401, "UNAUTHORIZED", "Нужен вход"))
    jwt.invalid_token_loader(lambda _: error(401, "UNAUTHORIZED", "Неверный токен"))
    jwt.expired_token_loader(lambda *_: error(401, "UNAUTHORIZED", "Войдите заново"))

    app.register_blueprint(auth.bp)
    app.register_blueprint(api.bp)
    app.register_error_handler(
        ApiError, lambda e: error(e.status, e.code, e.message, e.fields))
    app.register_error_handler(
        HTTPException, lambda e: error(e.code, "HTTP_ERROR", e.name))

    @app.cli.command("create-admin")
    def create_admin():
        """Создать администратора из переменных ADMIN_EMAIL и ADMIN_PASSWORD."""
        email, password = os.getenv("ADMIN_EMAIL", "").lower(), os.getenv("ADMIN_PASSWORD", "")
        if not email or not auth.valid_password(password):
            raise click.ClickException("Нужны ADMIN_EMAIL и ADMIN_PASSWORD (от 8 символов)")
        if User.query.filter_by(email=email).first():
            click.echo("Такой пользователь уже есть")
            return
        db.session.add(User(name="Админ", email=email, role="admin",
                            password_hash=auth.hash_password(password)))
        db.session.commit()
        click.echo("Администратор создан")

    with app.app_context():
        db.create_all()
    return app
