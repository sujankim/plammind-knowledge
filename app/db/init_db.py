from app.db.base import Base
from app.db.session import engine

# Import models so their tables are registered.
from app.models.booking import InterviewBooking
from app.models.document import Document


def create_tables() -> None:
    """Create database tables that do not already exist."""

    Base.metadata.create_all(bind=engine)
    print("Database tables created successfully.")


if __name__ == "__main__":
    create_tables()