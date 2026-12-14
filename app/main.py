from fastapi import FastAPI, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import select
from app.database import get_db
from app.models import User
from app.security import hash_password
from app.schemas import UserRead, UserCreate, Token
from fastapi.security import OAuth2PasswordRequestForm
from app.security import verify_password, create_access_token
from app.deps import get_current_user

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


@app.post("/login", response_model=Token)
def login(
    form: OAuth2PasswordRequestForm = Depends(), 
    db: Session = Depends(get_db)
):
    user = db.scalar(select(User).where(User.email == form.username))
    if not user or not verify_password(form.password, user.password_hash):
        raise HTTPException(
            status_code=401,
            detail="Invalid email or password"
        )
    token = create_access_token(user.id)

    return {"access_token": token, "token_type": "bearer"}


@app.get("/me", response_model=UserRead)
def read_me(current_user: User = Depends(get_current_user)):
    return current_user
