# Job-Tracker-API

## Configuration

Set `SECRET_KEY` in your local `.env` to a cryptographically random value of at
least 32 bytes for HS256. Rotating this key invalidates existing access tokens;
users must log in again. A valid process environment value takes precedence; if
it is missing or too short, the app uses a valid key from the project `.env`.
