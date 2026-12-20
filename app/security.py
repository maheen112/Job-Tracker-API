import bcrypt
from datetime import datetime, timedelta, timezone
import os
import jwt
from pathlib import Path
from dotenv import dotenv_values, load_dotenv


load_dotenv()
SECRET_KEY = os.getenv("SECRET_KEY")
if SECRET_KEY is None or len(SECRET_KEY.encode("utf-8")) < 32:
    dotenv_key = dotenv_values(
        Path(__file__).resolve().parent.parent / ".env"
    ).get("SECRET_KEY")
    if dotenv_key is not None and len(dotenv_key.encode("utf-8")) >= 32:
        SECRET_KEY = dotenv_key

if SECRET_KEY is None or len(SECRET_KEY.encode("utf-8")) < 32:
    raise RuntimeError(
        "SECRET_KEY must be configured with at least 32 bytes for HS256 "
        "in the process environment or project .env file."
    )

ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30


def hash_password(password: str) -> str:
    password_bytes = password.encode("utf-8")
    salt = bcrypt.gensalt()
    hashed = bcrypt.hashpw(password_bytes, salt)
    return hashed.decode("utf-8")


def verify_password(password: str, password_hash: str) -> bool:
    return bcrypt.checkpw(
        password.encode("utf-8"),
        password_hash.encode("utf-8"),
    )


def create_access_token(user_id: int) -> str:
    payload = {
        "sub": str(user_id), 
        "exp": datetime.now(timezone.utc)
        + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES),
    }

    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)


if __name__ == "__main__":
    h = hash_password("test123456")
    print(h)
    print(verify_password("test12345", h))
    print(verify_password("wrong", h))
