# LIFELINE – Blood Bank Management (Flask)

A minimal, runnable Blood Bank Management system built with Flask. It includes authentication, donors, donations with auto component creation, inventory (components), hospitals, and hospital requests, plus a simple dashboard.

## Features
- Auth: register, login, logout (Flask-Login)
- Donors: add/list
- Donations: record donation and auto-create components (RBC, Plasma, Platelets) with expiries
- Hospitals: add/list
- Requests: create/list
- Dashboard: counts for donors, available components, and pending requests
- SQLite database by default

## Tech Stack
- Python 3.10+
- Flask, SQLAlchemy, Flask-Migrate, Flask-Login, WTForms
- Bootstrap 5 for UI

## Setup (Windows PowerShell)

1) Clone or open this folder in your workspace.

2) Create and activate a virtual environment:
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

3) Install dependencies:
```powershell
pip install -r requirements.txt
```

4) (Optional) Create a `.env` file to override defaults (see `ENV_EXAMPLE.txt`):
```
SECRET_KEY=change-me
DATABASE_URL=sqlite:///bloodbank.db
FLASK_ENV=development
```

5) Initialize the database (first time only):
```powershell
$env:FLASK_APP = "run.py"
flask db init
flask db migrate -m "init"
flask db upgrade
```

6) Run the app:
```powershell
python run.py
```
The server will start on http://127.0.0.1:5000

7) Create the first user (admin):
- Visit `http://127.0.0.1:5000/auth/register` and create an account
- Then login at `http://127.0.0.1:5000/auth/login`

## Seeding Example Data

After running migrations, you can seed example users, donors, and hospitals:
```powershell
python seed.py
```

Seeded users (passwords):
- admin@example.com / admin123 (admin)
- tech@example.com / tech123 (technician)
- inventory@example.com / inventory123 (inventory)
- hospital@example.com / hospital123 (hospital)

## Admin: Manage User Roles
- Login as an admin and visit `/admin/users` to change roles.

## App Structure
```
app/
  __init__.py        # app factory, config, extensions
  models.py          # SQLAlchemy models
  auth/
    __init__.py
    routes.py        # register/login/logout
  main/
    __init__.py
    routes.py        # dashboard, donors, donations, hospitals, requests
templates/
  base.html
  login.html
  register.html
  dashboard.html
  donors.html
  donations.html
  hospitals.html
  requests.html
run.py               # Flask entry point
requirements.txt
```

## Notes
- Auto component creation is simplified (RBC, Plasma, Platelets) with generic expiries; adjust logic in `app/models.py:calculate_expiry` as needed.
- Role-based access can be extended by checking `current_user.role` in views.
- For production, set real `SECRET_KEY` and use a production database (e.g., Postgres) via `DATABASE_URL`.
