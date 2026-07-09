"""Engine + session factory. UI code must never import this — services only."""
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session

from app import config
from app.db.models import Base

_engine = None
_SessionLocal = None


def init_db(db_path=None):
    global _engine, _SessionLocal
    config.ensure_dirs()
    path = db_path or config.DB_PATH
    _engine = create_engine(f"sqlite:///{path}", future=True)
    Base.metadata.create_all(_engine)
    _SessionLocal = sessionmaker(bind=_engine, expire_on_commit=False, future=True)
    return _SessionLocal


def get_session() -> Session:
    if _SessionLocal is None:
        init_db()
    return _SessionLocal()
