import os

from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

# Example:
# postgresql://postgres:password@localhost:5432/taskdb
DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://postgres:postgres@localhost:5432/taskdb")

engine = create_engine(DATABASE_URL, pool_pre_ping=True)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()

# ------------------------------------------------------------
# File recap (memory notes)
# This file creates the SQLAlchemy database setup used by the app.
# 1) DATABASE_URL picks PostgreSQL connection details from environment
#    variables, with a local default for development.
# 2) engine is the main DB connection factory.
# 3) SessionLocal creates per-request DB sessions.
# 4) Base is inherited by models (for example User) so SQLAlchemy knows
#    which tables should exist.
# Flow: main.py imports SessionLocal and engine from here, then routes use
# get_db() to open and close sessions safely for each request.
# ------------------------------------------------------------
