from fastapi import FastAPI, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import select, delete, func
from app.database import get_db
from app.models import User, Company, Application, StatusHistory, Interview
from app.schemas import (
    UserRead,
    UserCreate,
    Token,
    CompanyCreate,
    CompanyRead,
    ApplicationCreate,
    ApplicationRead,
    ApplicationUpdate,
    AnalyticsSummary,
    WeeklyCount
)
from fastapi.security import OAuth2PasswordRequestForm
from app.security import verify_password, create_access_token, hash_password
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


@app.post("/companies", response_model=CompanyRead, status_code=201)
def create_company(
    company: CompanyCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    new_company = Company(
        name=company.name,
        website=company.website,
        notes=company.notes,
        user_id=current_user.id,
    )
    db.add(new_company)
    db.commit()
    db.refresh(new_company)
    return new_company


@app.get("/companies", response_model=list[CompanyRead])
def list_companies(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    return db.scalars(
        select(Company).where(Company.user_id == current_user.id)
    ).all()


@app.post("/applications", response_model=ApplicationRead, status_code=201)
def create_application(
    application: ApplicationCreate,
    current_user:  User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    company = db.get(Company, application.company_id)

    if company is None or company.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="Company not found")

    new_application = Application(
        **application.model_dump(),
        user_id=current_user.id
    )

    db.add(new_application)
    db.commit()
    db.refresh(new_application)
    return new_application


@app.get("/applications", response_model=list[ApplicationRead])
def list_application(
    status: str | None = None,
    company_id: int | None = None,
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0), 
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    query = select(Application).where(Application.user_id == current_user.id)

    if status:
        query = query.where(Application.status == status)

    if company_id:
        query = query.where(Application.company_id == company_id)

    query = query.order_by(Application.id.desc()).limit(limit).offset(offset)

    return db.scalars(query).all()


def get_owned_application(db, application_id, user_id) -> Application:
    application = db.get(Application, application_id)

    if application is None or application.user_id != user_id:
        raise HTTPException(status_code=404, detail="Application not found")

    return application


@app.get("/applications/{application_id}", response_model=ApplicationRead)
def get_application(
    application_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    return get_owned_application(db, application_id, current_user.id)


@app.patch("/applications/{application_id}", response_model=ApplicationRead)
def update_application(
    application_id: int,
    changes: ApplicationUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    application = get_owned_application(db, application_id, current_user.id)

    data = changes.model_dump(exclude_unset=True)

    if "status" in data and data["status"] != application.status:
        db.add(
            StatusHistory(
                application_id=application.id,
                old_status=application.status,
                new_status=data["status"]
            )
        )

    for field, value in data.items():
        setattr(application, field, value)

    db.commit()
    db.refresh(application)
    return application


@app.delete("/applications/{application_id}", status_code=204)
def delete_application(
    application_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    application = get_owned_application(db, application_id, current_user.id)

    db.execute(
        delete(StatusHistory).where(
            StatusHistory.application_id == application.id
        )
    )
    db.execute(
        delete(Interview).where(Interview.application_id == application.id)
    )
    db.delete(application)
    db.commit()


@app.get("/analytics/summary", response_model=AnalyticsSummary)
def analytics_user(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    query = (
        select(Application.status, func.count(Application.id))
        .where(Application.user_id == current_user.id)
        .group_by(Application.status)
    )
    rows = db.execute(query).all()

    status_counts = {status: count for status, count in rows}
    total_applications = sum(status_counts.values())

    return {
        "total_applications": total_applications,
        "status_counts": status_counts,
        "total": total_applications,
        "by_status": status_counts,
    }


@app.get("/analytics/weekly", response_model=list[WeeklyCount])
def week_analytics(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    week = func.yearweek(Application.applied_at, 1)

    query = (
        select(week, func.count())
        .where(
            Application.user_id == current_user.id,
            Application.applied_at.is_not(None),
        )
        .group_by(week)
        .order_by(week)
    )
    rows = db.execute(query).all()
    return [
        {"week": week_number, "total": count}
        for week_number, count in rows
    ]
