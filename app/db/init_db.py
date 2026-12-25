# Import models so their tables are registered.
import app.models.booking
import app.models.document  # noqa: F401
from app.db.base import Base
from app.db.session import engine


def create_tables() -> None:
    """Create database tables that do not already exist."""

    Base.metadata.create_all(bind=engine)
    print("Database tables created successfully.")


if __name__ == "__main__":
    create_tables()