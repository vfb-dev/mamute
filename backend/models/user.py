from ._base import _PayloadModel

from sqlalchemy import Text
from sqlmodel import Field, SQLModel


class User(_PayloadModel):
    name: str
    email: str
    image: str | None = None
    clerk_id: str


class UserTable(SQLModel, table=True):
    __tablename__ = "users"

    clerk_id: str = Field(primary_key=True, sa_type=Text)
    name: str = Field(sa_type=Text)
    email: str = Field(sa_type=Text)
    image: str | None = Field(default=None, sa_type=Text)
