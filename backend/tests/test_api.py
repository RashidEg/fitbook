from datetime import timedelta

import pytest

from app import create_app
from auth import hash_password
from models import User, db, now


@pytest.fixture
def app():
    return create_app({"TESTING": True, "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:",
                       "JWT_SECRET_KEY": "test-only-key-" * 4})


@pytest.fixture
def client(app):
    return app.test_client()


def login(client, email, password="password123"):
    token = client.post("/api/auth/login",
                        json={"email": email, "password": password}).get_json()["token"]
    return {"Authorization": f"Bearer {token}"}


def user(client, email="u@test.ru"):
    client.post("/api/auth/register",
                json={"name": "U", "email": email, "password": "password123"})
    return login(client, email)


@pytest.fixture
def admin(app, client):
    with app.app_context():
        db.session.add(User(name="A", email="a@test.ru", role="admin",
                            password_hash=hash_password("password123")))
        db.session.commit()
    return login(client, "a@test.ru")


def make_workout(client, admin, capacity=1, days=1):
    trainer = client.post("/api/trainers", headers=admin,
                          json={"name": "Т", "specialization": "Йога"}).get_json()["data"]
    return client.post("/api/workouts", headers=admin, json={
        "title": "Morning Yoga", "type": "yoga", "trainer_id": trainer["id"],
        "start_time": (now() + timedelta(days=days)).isoformat(),
        "duration_min": 60, "capacity": capacity}).get_json()["data"]["id"]


def test_register_validation(client):
    res = client.post("/api/auth/register",
                      json={"name": "U", "email": "bad", "password": "1"})
    assert res.status_code == 400
    assert {"email", "password"} <= set(res.get_json()["error"]["fields"])


def test_login_wrong_password(client):
    user(client)
    res = client.post("/api/auth/login", json={"email": "u@test.ru", "password": "x"})
    assert res.status_code == 401


def test_user_cannot_create_workout(client):
    assert client.post("/api/workouts", headers=user(client), json={}).status_code == 403


def test_pagination_and_search(client, admin):
    for _ in range(11):
        make_workout(client, admin)
    res = client.get("/api/workouts?page=2&q=yoga").get_json()
    assert res["meta"]["total"] == 11 and len(res["data"]) == 1


def test_booking_edit_cancel(client, admin):
    wid, head = make_workout(client, admin), user(client)
    assert client.post("/api/bookings", json={"workout_id": wid}).status_code == 401
    res = client.post("/api/bookings", headers=head, json={"workout_id": wid})
    assert res.status_code == 201
    url = f"/api/bookings/{res.get_json()['data']['id']}"
    assert client.put(url, headers=head, json={"comment": "ок"}).status_code == 200
    assert client.delete(url, headers=head).get_json()["data"]["status"] == "cancelled"


def test_booking_limits(client, admin):
    wid, first = make_workout(client, admin), user(client)
    past = make_workout(client, admin, days=-1)

    def book(head, workout_id):
        return client.post("/api/bookings", headers=head,
                           json={"workout_id": workout_id}).status_code

    assert book(first, wid) == 201
    assert book(first, wid) == 409
    assert book(user(client, "v@test.ru"), wid) == 409
    assert book(first, past) == 409


def test_foreign_booking(client, admin):
    wid = make_workout(client, admin)
    res = client.post("/api/bookings", headers=user(client), json={"workout_id": wid})
    url = f"/api/bookings/{res.get_json()['data']['id']}"
    assert client.delete(url, headers=user(client, "v@test.ru")).status_code == 403
    assert client.delete(url, headers=admin).status_code == 200


def test_password_change(client):
    head = user(client)
    url = "/api/auth/password"
    wrong = {"old_password": "нет", "new_password": "newpassword1"}
    assert client.put(url, headers=head, json=wrong).status_code == 400
    right = {"old_password": "password123", "new_password": "newpassword1"}
    assert client.put(url, headers=head, json=right).status_code == 200
    assert login(client, "u@test.ru", "newpassword1")


def test_filters(client, admin):
    make_workout(client, admin)
    assert client.get("/api/workouts?type=yoga").get_json()["meta"]["total"] == 1
    assert client.get("/api/workouts?type=cardio").get_json()["meta"]["total"] == 0
    assert client.get("/api/workouts?trainer_id=999").get_json()["meta"]["total"] == 0


def test_admin_update_delete(client, admin):
    wid = make_workout(client, admin)
    trainer = client.get("/api/trainers").get_json()["data"][0]["id"]
    url = f"/api/trainers/{trainer}"
    assert client.delete(url, headers=admin).status_code == 409
    new = {"name": "Новый", "specialization": "Кардио"}
    assert client.put(url, headers=admin, json=new).status_code == 200
    assert client.delete(f"/api/workouts/{wid}", headers=admin).status_code == 204
    assert client.delete(url, headers=admin).status_code == 204
