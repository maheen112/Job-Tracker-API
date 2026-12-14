import jwt
from fastapi import Depends, HTTPException
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import User
from app.security import SECRET_KEY, ALGORITHM

oath2_scheme = OAuth2PasswordBearer(tokenUrl="login")


def get_current_user(
        token: str = Depends(oath2_scheme), 
        db: Session = Depends(get_db)
) -> User: 
    credentials_errors = HTTPException(
        status_code=401,
        detail="Invalid or expired token"
    )
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
    except jwt.InvalidTokenError:
        raise credentials_errors

    user_id = payload.get("sub")
    if user_id is None:
        raise credentials_errors
    user = db.get(User, int(user_id))

    if user is None:
        raise credentials_errors

    return user
