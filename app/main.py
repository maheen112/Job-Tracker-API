from fastapi import FastAPI, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import select
from app.database import get_db
from app.models import User
from app.security import hash_password
from app.schemas import UserRead, UserCreate


app = FastAPI(title='Job Tracker API')


@app.get('/')
def welcome():
    return {'message': 'Welcome to the Job Tracker API'}


@app.get('/health')
def health():
    return {'status': 'Okay'}


@app.post("/users", response_model=UserRead, status_code=201)
def create_user(user: UserCreate, db: Session = Depends(get_db)):
    existing = db.scalar((select(User).where(User.email == user.email)))

    if existing:
        raise HTTPException(status_code=400, detail="User already exists")
    new_user = User(
        email=user.email,
        password_hash=hash_password(user.password)
    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    return new_user
