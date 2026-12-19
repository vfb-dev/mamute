import os

import psycopg
from fastapi import FastAPI

app = FastAPI()


@app.get("/health/db")
def database_health():
    with psycopg.connect(os.environ["DATABASE_URL"], connect_timeout=3) as conn:
        database, = conn.execute("SELECT current_database()").fetchone()
    return {"database": database}