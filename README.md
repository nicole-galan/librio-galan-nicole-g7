# LIBRIO

LIBRIO is a personal bookshelf web app built with Django. Readers search Google Books, save books to their shelf and write notes for each book. An Admin account manages users.

## Deployment

- **Live site:** https://YOUR-APP-NAME.onrender.com  *(replace with your Render URL)*
- **Hosting:** Render (free web service) with a Supabase PostgreSQL database
- **Note:** free hosting sleeps when unused, so the first load can take about a minute.

## Test Accounts

| Role | Username | Email | Password |
|------|----------|-------|----------|
| Admin | `admin` | `admin.librio@gmail.com` | `admin00` |
| Reader | `reader` | `reader.librio@gmail.com` | `reader00` |

These are test passwords only. The Reader account comes with sample books and notes.

## Deployment Steps

1. **Create the database.** In Supabase create a project, click **Connect**, and copy the **Session pooler** connection string (Render's free plan cannot reach Supabase's direct IPv6 address). Replace `[YOUR-PASSWORD]` in it with your database password. This is your `DATABASE_URL`.
2. **Push the code.** Merge `develop` into `main` through a Pull Request and push to GitHub.
3. **Create the web service.** In Render choose **New > Web Service** and connect the GitHub repository (or use **New > Blueprint** to read `render.yaml`).
   - Branch: `main`
   - Runtime: Python 3
   - Build command:
     ```
     pip install -r requirements.txt && python manage.py collectstatic --no-input && python manage.py migrate --no-input && python manage.py create_librio_admin && python manage.py seed_demo_data
     ```
   - Start command: `gunicorn config.wsgi:application`
   - Instance type: Free
4. **Set the environment variables** in Render (see the table below).
5. **Deploy**, then open the Render URL. The build applies all migrations to Supabase and creates the Admin and Reader test accounts with sample data.
6. **Check it:** open the site in a private window, log in as both roles, and visit a wrong URL to confirm the custom 404 page appears.

## Environment Variables

Secrets are kept out of the code. Locally they live in a `.env` file, which is listed in `.gitignore` and is never committed. On Render they are set in the service's **Environment** tab.

| Variable | Purpose |
|----------|---------|
| `SECRET_KEY` | Django secret key |
| `DEBUG` | `True` for development, `False` in production (shows the custom 403/404/500 pages) |
| `ALLOWED_HOSTS` | Comma-separated hosts, e.g. `localhost,127.0.0.1` (Render's hostname is added automatically) |
| `CSRF_TRUSTED_ORIGINS` | Optional extra origins, e.g. `https://your-app.onrender.com` (Render's URL is added automatically) |
| `DATABASE_URL` | Supabase PostgreSQL connection string |
| `GOOGLE_BOOKS_API_KEY` | Google Books API key |
| `PYTHON_VERSION` | Render only: `3.13.5` |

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
