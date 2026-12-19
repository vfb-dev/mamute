import os

from sqlalchemy import make_url
from sqlmodel import SQLModel, create_engine

from models.plan import PlanTable
from models.user import UserTable


if __name__ == "__main__":
    database_url = os.getenv("DATABASE_URL")
    if not database_url:
        raise SystemExit("Set DATABASE_URL in backend/.env before initializing the database.")

    url = make_url(database_url).set(drivername="postgresql+psycopg")
    engine = create_engine(url, connect_args={"connect_timeout": 5})
    SQLModel.metadata.create_all(
        engine,
        tables=[UserTable.__table__, PlanTable.__table__],
    )
    print("The users and plans tables are ready.")
