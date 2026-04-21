from sqlalchemy import Column, ForeignKey, Integer, String, Text
from sqlalchemy.orm import relationship

from database import Base


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String, unique=True, index=True, nullable=False)
    hashed_password = Column(String, nullable=False)
    tasks = relationship("Task", back_populates="owner", cascade="all, delete-orphan")


class Task(Base):
    __tablename__ = "tasks"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String, nullable=False)
    description = Column(Text, nullable=True)
    status = Column(String, nullable=False, default="pending")
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)

    owner = relationship("User", back_populates="tasks")


# ------------------------------------------------------------
# File recap (memory notes)
# This file defines database table structures (ORM models).
# User maps to the "users" table in PostgreSQL.
# - id: primary key
# - email: unique login identity
# - hashed_password: stored password hash (never plain text)
# Task maps to the "tasks" table with user ownership.
# - user_id links each task to its creator (User.id)
# Flow: signup writes a new User row; login/token queries User by email;
# task CRUD always filters by current user's id.
# ------------------------------------------------------------
