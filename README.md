# Job Tracker API

A REST API for tracking job applications from **saved** through **offer**.
It is built with FastAPI, SQLAlchemy, and MySQL, with JWT-protected endpoints
and per-user data isolation.

## Screenshots

### Swagger UI

![Swagger UI showing the Job Tracker API endpoints](docs/swagger.png)

### Frontend dashboard

![Job Tracker dashboard with application counts and recent applications](docs/frontend-dashboard.png)

### Applications

![Job Tracker application list with filters and statuses](docs/frontend-applications.png)

### Companies

![Job Tracker companies page](docs/frontend-companies.png)

Run the API locally and open <http://127.0.0.1:8000/docs> to try the endpoints.

## Features

- Register users and authenticate with JWT bearer tokens
- Hash passwords with bcrypt
- Create and list companies owned by the authenticated user
- Create, list, retrieve, update, and delete job applications
- Track application status: `saved`, `applied`, `interview`, `offer`, or
  `rejected`
- Record status changes in the status history table
- Filter and paginate application lists
- View application counts by status and by week
- Run tests against a separately configured test database
- Use the Streamlit frontend to manage companies and applications

## Tech stack

- Python 3.14
- FastAPI and Pydantic v2
- Streamlit
- SQLAlchemy 2.x
- MySQL with PyMySQL
- Requests, PyJWT, and bcrypt
- pytest

## Getting started

### Prerequisites

- Python 3.14
- MySQL 8 running locally or reachable from your machine
- Git

### 1. Clone and install dependencies

```powershell
git clone https://github.com/maheen112/Job-Tracker-API.git
Set-Location Job-Tracker-API
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

If PowerShell prevents virtual environment activation, allow scripts for the
current terminal with `Set-ExecutionPolicy -Scope Process -ExecutionPolicy
RemoteSigned`, then activate again.

### 2. Create the databases

Create a development database and a separate test database in MySQL:

```sql
CREATE DATABASE jobtracker CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE DATABASE jobtracker_test CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
```

### 3. Configure environment variables

Copy the example file and replace its placeholder values:

```powershell
Copy-Item .env.example .env
```

Set `DATABASE_URL` and `TEST_DATABASE_URL` to your MySQL connection URLs. The
test URL **must end in `_test`**; the test setup checks this before running.
Set `SECRET_KEY` to a random value of at least 32 bytes. You can generate one
with:

```powershell
python -c "import secrets; print(secrets.token_hex(32))"
```

The application reads configuration from the process environment or the
project's `.env` file. Keep `.env` private; it is excluded from Git.

### 4. Create tables and run the API

```powershell
python -m app.models
uvicorn app.main:app --reload
```

The model command creates the tables in the database configured by
`DATABASE_URL`. It is a simple setup mechanism, not a database migration
system. Once the server is running:

- Interactive Swagger UI: <http://127.0.0.1:8000/docs>
- ReDoc: <http://127.0.0.1:8000/redoc>
- Health check: <http://127.0.0.1:8000/health>

## Streamlit frontend

Leave the API running, open a second terminal in the project directory, and
start the frontend:

```powershell
streamlit run frontend/app.py
```

The frontend opens at <http://localhost:8501>. By default it connects to the
API at `http://127.0.0.1:8000`. To use a different API address, set `API_URL`
before starting Streamlit:

```powershell
$env:API_URL = "http://127.0.0.1:8000"
streamlit run frontend/app.py
```

The frontend includes registration and login, an analytics dashboard, company
management, and application filtering, creation, editing, and deletion. It
keeps the JWT in the Streamlit session and sends it only to the API.

## Running the tests

With `TEST_DATABASE_URL` configured in `.env`, run:

```powershell
pytest -v
```

Tests use the database whose URL is in `TEST_DATABASE_URL`; never point it at
your development or production database.

## API overview

| Method | Path | Description | Authentication |
|---|---|---|---|
| `GET` | `/` | Welcome message | No |
| `GET` | `/health` | Health check | No |
| `POST` | `/users` | Register a user | No |
| `POST` | `/login` | Get a JWT access token | No |
| `GET` | `/me` | Get the authenticated user | Bearer token |
| `GET`, `POST` | `/companies` | List or create companies | Bearer token |
| `GET`, `POST` | `/applications` | List or create applications | Bearer token |
| `GET`, `PATCH`, `DELETE` | `/applications/{application_id}` | Retrieve, update, or delete an application | Bearer token |
| `GET` | `/analytics/summary` | Counts by application status | Bearer token |
| `GET` | `/analytics/weekly` | Application counts by week | Bearer token |

`POST /login` accepts form fields named `username` (the user's email) and
`password`. Use the returned `access_token` as a bearer token in the
`Authorization` header for protected endpoints. Tokens expire after 30 minutes.

### Application list filters

`GET /applications` accepts the following query parameters:

| Parameter | Description | Default |
|---|---|---|
| `status` | Filter by status | No filter |
| `company_id` | Filter by company | No filter |
| `limit` | Page size, from 1 to 100 | `20` |
| `offset` | Number of records to skip (0 or greater) | `0` |

For example:

```text
GET /applications?status=applied&limit=10&offset=0
```

### Example workflow

1. Register with `POST /users`, sending JSON such as
   `{"email":"you@example.com","password":"your-password"}`. Passwords must be
   8–12 characters.
2. Log in with `POST /login` and copy the returned access token.
3. In Swagger UI, click **Authorize** and enter the token, or send it as
   `Authorization: Bearer <token>`.
4. Create a company with `POST /companies`, then create an application using
   its `company_id`.

## Data model

The SQLAlchemy models create these tables:

- `users`
- `company`
- `applications`
- `status_histories`
- `contacts`
- `interviews`

Users own their companies and applications. Companies are associated with
applications and contacts; applications are associated with status history
entries and interviews. Contacts and interviews currently have database
models, but no HTTP endpoints.

## Design and security

- The authenticated user's ID determines ownership; clients cannot assign
  records to another user through request bodies.
- Queries return only the authenticated user's companies and applications.
- Attempts to access another user's application return `404`, avoiding
  disclosure of whether another user's record exists.
- Request and response schemas are separate from database models; user
  responses do not include password hashes.
- Passwords are hashed with bcrypt. JWTs are signed with HS256 using
  `SECRET_KEY`.
- Changing an application's status records the old and new values in
  `status_histories`.

## Roadmap

- Add Alembic database migrations
- Add Docker and GitHub Actions CI
- Deploy the API
