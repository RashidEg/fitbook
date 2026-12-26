"""Тренеры, тренировки, записи и статистика."""
from datetime import datetime, timedelta, timezone

from flask import Blueprint, jsonify, request

from models import Booking, Trainer, User, Workout, db, now
from utils import ApiError, admin_required, body, check, current_user, paginate, text

bp = Blueprint("api", __name__, url_prefix="/api")
TYPES = ("strength", "cardio", "yoga")


def save(item, status=200):
    db.session.add(item)
    db.session.commit()
    return jsonify(data=item.to_dict()), status


def remove(item):
    db.session.delete(item)
    db.session.commit()
    return "", 204


# Тренеры
def fill_trainer(trainer):
    data, errors = body(), {}
    trainer.name = text(data, "name", errors)
    trainer.specialization = text(data, "specialization", errors)
    check(errors)
    return trainer


@bp.get("/trainers")
def trainers():
    return jsonify(data=[t.to_dict() for t in Trainer.query.order_by(Trainer.name)])


@bp.post("/trainers")
@admin_required
def add_trainer():
    return save(fill_trainer(Trainer()), 201)


@bp.put("/trainers/<int:item_id>")
@admin_required
def edit_trainer(item_id):
    return save(fill_trainer(db.get_or_404(Trainer, item_id)))


@bp.delete("/trainers/<int:item_id>")
@admin_required
def delete_trainer(item_id):
    trainer = db.get_or_404(Trainer, item_id)
    if Workout.query.filter_by(trainer_id=item_id).first():
        raise ApiError(409, "CONFLICT", "У тренера есть тренировки")
    return remove(trainer)


# Тренировки
def fill_workout(workout):
    data, errors = body(), {}
    title = text(data, "title", errors)
    if data.get("type") not in TYPES:
        errors["type"] = "strength, cardio или yoga"
    trainer_id = data.get("trainer_id")
    if type(trainer_id) is not int or not db.session.get(Trainer, trainer_id):
        errors["trainer_id"] = "Выберите тренера"
    for key, low, high in (("duration_min", 15, 180), ("capacity", 1, 50)):
        if type(data.get(key)) is not int or not low <= data[key] <= high:
            errors[key] = f"Число от {low} до {high}"
    try:
        start = datetime.fromisoformat(data["start_time"].replace("Z", "+00:00"))
        if start.tzinfo:
            start = start.astimezone(timezone.utc).replace(tzinfo=None)
    except (KeyError, ValueError, AttributeError):
        errors["start_time"] = "Укажите дату и время"
    check(errors)
    if workout.id and data["capacity"] < workout.taken():
        raise ApiError(409, "CONFLICT", "Мест меньше, чем уже записано")
    workout.title, workout.type, workout.trainer_id = title, data["type"], trainer_id
    workout.start_time = start
    workout.duration_min, workout.capacity = data["duration_min"], data["capacity"]
    return workout


@bp.get("/workouts")
def workouts():
    args, query = request.args, Workout.query
    if args.get("date"):
        try:
            day = datetime.strptime(args["date"], "%Y-%m-%d")
        except ValueError:
            check({"date": "Формат ГГГГ-ММ-ДД"})
        query = query.filter(Workout.start_time >= day,
                             Workout.start_time < day + timedelta(days=1))
    if args.get("trainer_id", type=int):
        query = query.filter_by(trainer_id=args.get("trainer_id", type=int))
    if args.get("type"):
        query = query.filter_by(type=args["type"])
    if args.get("q"):
        query = query.filter(Workout.title.icontains(args["q"], autoescape=True))
    order = Workout.start_time.desc() if args.get("sort") == "desc" else Workout.start_time
    return paginate(query.order_by(order, Workout.id))


@bp.get("/workouts/<int:item_id>")
def workout(item_id):
    return jsonify(data=db.get_or_404(Workout, item_id).to_dict())


@bp.post("/workouts")
@admin_required
def add_workout():
    return save(fill_workout(Workout()), 201)


@bp.put("/workouts/<int:item_id>")
@admin_required
def edit_workout(item_id):
    return save(fill_workout(db.get_or_404(Workout, item_id)))


@bp.delete("/workouts/<int:item_id>")
@admin_required
def delete_workout(item_id):
    item = db.get_or_404(Workout, item_id)
    if Booking.query.filter_by(workout_id=item_id).first():
        raise ApiError(409, "CONFLICT", "На тренировку есть записи")
    return remove(item)


# Записи
def get_comment(data):
    comment = data.get("comment") or ""
    if not isinstance(comment, str) or len(comment) > 200:
        check({"comment": "До 200 символов"})
    return comment.strip() or None


def own_booking(item_id):
    user, booking = current_user(), db.get_or_404(Booking, item_id)
    if user.role != "admin":
        if booking.user_id != user.id:
            raise ApiError(403, "FORBIDDEN", "Это чужая запись")
        if booking.workout.start_time <= now():
            raise ApiError(409, "CONFLICT", "Тренировка уже началась")
    return booking


@bp.get("/bookings")
def bookings():
    user, query = current_user(), Booking.query
    if user.role != "admin":
        query = query.filter_by(user_id=user.id)
    return paginate(query.order_by(Booking.id.desc()))


@bp.post("/bookings")
def add_booking():
    user, data = current_user(), body()
    comment = get_comment(data)
    if type(data.get("workout_id")) is not int:
        check({"workout_id": "Выберите тренировку"})
    # блокировка строки (в PostgreSQL), чтобы двое не заняли последнее место
    item = db.session.get(Workout, data["workout_id"], with_for_update=True)
    if not item:
        raise ApiError(404, "NOT_FOUND", "Тренировка не найдена")
    if item.start_time <= now():
        raise ApiError(409, "CONFLICT", "Тренировка уже прошла")
    booking = Booking.query.filter_by(user_id=user.id, workout_id=item.id).first()
    if booking and booking.status == "active":
        raise ApiError(409, "CONFLICT", "Вы уже записаны")
    if item.taken() >= item.capacity:
        raise ApiError(409, "CONFLICT", "Свободных мест нет")
    booking = booking or Booking(user_id=user.id, workout_id=item.id)
    booking.status, booking.comment = "active", comment
    return save(booking, 201)


@bp.put("/bookings/<int:item_id>")
def edit_booking(item_id):
    booking = own_booking(item_id)
    booking.comment = get_comment(body())
    return save(booking)


@bp.delete("/bookings/<int:item_id>")
def cancel_booking(item_id):
    booking = own_booking(item_id)
    booking.status = "cancelled"
    return save(booking)


@bp.get("/stats")
@admin_required
def stats():
    return jsonify(data={"users": User.query.count(), "workouts": Workout.query.count(),
                         "active_bookings": Booking.query.filter_by(status="active").count()})
