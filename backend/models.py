"""Таблицы базы данных."""
from datetime import datetime, timezone

from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()


def now():
    """Текущее время UTC (без часового пояса, так оно хранится в БД)."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


class User(db.Model):
    __tablename__ = "users"
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(255), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), nullable=False, default="user")
    created_at = db.Column(db.DateTime, default=now)

    def to_dict(self):
        return {"id": self.id, "name": self.name, "email": self.email, "role": self.role}


class Trainer(db.Model):
    __tablename__ = "trainers"
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    specialization = db.Column(db.String(100), nullable=False)

    def to_dict(self):
        return {"id": self.id, "name": self.name, "specialization": self.specialization}


class Workout(db.Model):
    __tablename__ = "workouts"
    id = db.Column(db.Integer, primary_key=True)
    trainer_id = db.Column(db.Integer, db.ForeignKey("trainers.id"), nullable=False)
    title = db.Column(db.String(100), nullable=False)
    type = db.Column(db.String(30), nullable=False)
    start_time = db.Column(db.DateTime, nullable=False)
    duration_min = db.Column(db.Integer, nullable=False)
    capacity = db.Column(db.Integer, nullable=False)
    trainer = db.relationship("Trainer")

    def taken(self):
        return Booking.query.filter_by(workout_id=self.id, status="active").count()

    def to_dict(self):
        return {
            "id": self.id, "title": self.title, "type": self.type,
            "start_time": self.start_time.isoformat() + "Z",
            "duration_min": self.duration_min, "capacity": self.capacity,
            "free": self.capacity - self.taken(), "trainer": self.trainer.to_dict(),
        }


class Booking(db.Model):
    __tablename__ = "bookings"
    __table_args__ = (db.UniqueConstraint("user_id", "workout_id"),)
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    workout_id = db.Column(db.Integer, db.ForeignKey("workouts.id"), nullable=False)
    comment = db.Column(db.String(200))
    status = db.Column(db.String(20), nullable=False, default="active")
    created_at = db.Column(db.DateTime, default=now)
    user = db.relationship("User")
    workout = db.relationship("Workout")

    def to_dict(self):
        return {"id": self.id, "comment": self.comment, "status": self.status,
                "user": self.user.to_dict(), "workout": self.workout.to_dict()}
