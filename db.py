# db.py
import os
from sqlalchemy import create_engine, event, text
from sqlalchemy.orm import sessionmaker

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./e2caf.db")

engine = create_engine(
    DATABASE_URL,
    # Required for SQLite when used from threaded servers like Uvicorn/Starlette
    connect_args={"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {},
    pool_pre_ping=True,
)

# Enforce foreign keys and set sane pragmas for SQLite
@event.listens_for(engine, "connect")
def _set_sqlite_pragmas(dbapi_connection, _):
    try:
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON;")
        cursor.execute("PRAGMA journal_mode=WAL;")
        cursor.execute("PRAGMA synchronous=NORMAL;")
        cursor.close()
    except Exception:
        # If not SQLite, ignore
        pass

SessionLocal = sessionmaker(bind=engine, autocommit=False, autoflush=False)

def get_db():
    db = SessionLocal()
    try:
        # Explicitly increase compound SELECT limit
        db.execute(text("PRAGMA SQLITE_LIMIT_COMPOUND_SELECT = 1000;"))
        yield db
    finally:
        db.close()