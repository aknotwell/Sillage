import os
import sqlalchemy as db

CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.normpath(os.path.join(CURRENT_DIR, "..", "data", "data.db"))
DATABASE_URL = f"sqlite:///{DB_PATH}"

engine = db.create_engine(DATABASE_URL)
def get_db():
    connection = engine.connect()
    try: 
        yield connection
    finally:
        connection.close()