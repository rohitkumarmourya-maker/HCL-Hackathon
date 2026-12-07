
from pathlib import Path
from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

# Store the database inside the backend folder
DB_PATH = Path(__file__).resolve().parent / "codesense.db"

DATABASE_URL = f"sqlite:///{DB_PATH.as_posix()}"

# Connect to SQLite
engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False}
)

# Create database sessions
SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine
)

Base = declarative_base()


# Provide a database connection for each API request
def get_db():
    db = SessionLocal()

    try:
        yield db
    finally:
        db.close()
