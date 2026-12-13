import os
from dotenv import load_dotenv
from sqlalchemy import create_engine

load_dotenv()
DATABASE_URL = os.getenv("DATABASE_URL")

engine = create_engine(DATABASE_URL)
print(DATABASE_URL)


if __name__ == "__main__":
    with engine.connect() as conn:
        print("Connected!")
