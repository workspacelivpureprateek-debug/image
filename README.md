# Workway Local (Laptop-hosted)

This is a lightweight, self-hosted operations system inspired by tools like Workway Pro.

## What it includes
- Dashboard with operational metrics.
- Employee directory.
- Project tracking.
- Task management with assignee, due date, and status.
- Local SQLite database (no external cloud dependency).

## Run on your laptop
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python app.py
```

Then open: `http://127.0.0.1:8000`

## Notes
- Data is saved in `workway_local.db` in this folder.
- This starter is intentionally simple and can be expanded with login/auth, reports, attendance, invoices, API integrations, and notifications.
