
## Running the Tests

LIBRIO includes automated Django tests for registration, login, the role-based dashboards, the profile page and the core Personal Bookshelf feature (add, view, edit, delete, notes, validation and access control).

1. Activate your virtual environment and install the requirements:

   ```
   pip install -r requirements.txt
   ```

2. Run all tests from the project folder (the folder that contains `manage.py`):

   ```
   python manage.py test
   ```

3. To run only one app's tests:

   ```
   python manage.py test books
   python manage.py test accounts
   ```

The tests use a temporary in-memory database and a mocked Google Books API, so they do not change your real data and do not need an internet connection or an API key. All tests should finish with `OK`.

## Environment Variables (.env)

Secrets are kept in a `.env` file, which is listed in `.gitignore` and is never committed.

| Variable | Purpose |
|----------|---------|
| `SECRET_KEY` | Django secret key |
| `DEBUG` | `True` for development, `False` to show the custom 403/404/500 pages |
| `ALLOWED_HOSTS` | Comma-separated hosts, e.g. `localhost,127.0.0.1` |
| `DATABASE_URL` | Database connection string |
| `GOOGLE_BOOKS_API_KEY` | Google Books API key |
