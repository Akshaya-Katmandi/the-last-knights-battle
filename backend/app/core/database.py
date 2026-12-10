import os

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker


class Base(DeclarativeBase):
    pass


DATABASE_URL = "postgresql+psycopg://localhost:5432/last_knights_battle"

engine = (
    create_engine(DATABASE_URL)
    if DATABASE_URL
    else None
)

SessionLocal = (
    sessionmaker(
        bind=engine,
        autoflush=False,
        autocommit=False
    )
    if engine
    else None
)
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
