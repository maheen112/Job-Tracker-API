import os
from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, DeclarativeBase

load_dotenv()
DATABASE_URL = os.getenv("DATABASE_URL")

SessionLOcal = sessionmaker(bind=engine, autoflush=False, autocommit=False)

engine = create_engine(DATABASE_URL)
print(DATABASE_URL)


if __name__ == "__main__":
    with engine.connect() as conn:
        print("Connected!")
