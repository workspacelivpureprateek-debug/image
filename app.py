from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Any

from flask import Flask, g, redirect, render_template, request, url_for

BASE_DIR = Path(__file__).parent
DB_PATH = BASE_DIR / "workway_local.db"

app = Flask(__name__)


def get_db() -> sqlite3.Connection:
    if "db" not in g:
        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row
        g.db = conn
    return g.db


@app.teardown_appcontext
def close_db(_: Any) -> None:
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db() -> None:
    db = sqlite3.connect(DB_PATH)
    db.executescript(
        """
        CREATE TABLE IF NOT EXISTS employees (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            role TEXT NOT NULL,
            email TEXT NOT NULL UNIQUE
        );

        CREATE TABLE IF NOT EXISTS projects (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            client TEXT NOT NULL,
            status TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS tasks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            employee_id INTEGER,
            project_id INTEGER,
            due_date TEXT,
            status TEXT NOT NULL,
            FOREIGN KEY(employee_id) REFERENCES employees(id),
            FOREIGN KEY(project_id) REFERENCES projects(id)
        );
        """
    )
    db.commit()
    db.close()


@app.route("/")
def dashboard() -> str:
    db = get_db()
    counts = {
        "employees": db.execute("SELECT COUNT(*) AS c FROM employees").fetchone()["c"],
        "projects": db.execute("SELECT COUNT(*) AS c FROM projects").fetchone()["c"],
        "tasks": db.execute("SELECT COUNT(*) AS c FROM tasks").fetchone()["c"],
        "open_tasks": db.execute(
            "SELECT COUNT(*) AS c FROM tasks WHERE status IN ('To Do', 'In Progress')"
        ).fetchone()["c"],
    }

    pipeline = db.execute(
        "SELECT status, COUNT(*) AS count FROM tasks GROUP BY status ORDER BY status"
    ).fetchall()

    recent_tasks = db.execute(
        """
        SELECT tasks.title, tasks.status, tasks.due_date,
               employees.name AS owner, projects.title AS project
        FROM tasks
        LEFT JOIN employees ON tasks.employee_id = employees.id
        LEFT JOIN projects ON tasks.project_id = projects.id
        ORDER BY tasks.id DESC
        LIMIT 8
        """
    ).fetchall()

    return render_template(
        "dashboard.html", counts=counts, pipeline=pipeline, recent_tasks=recent_tasks
    )


@app.route("/employees", methods=["GET", "POST"])
def employees() -> str:
    db = get_db()
    if request.method == "POST":
        db.execute(
            "INSERT INTO employees(name, role, email) VALUES(?, ?, ?)",
            (
                request.form["name"].strip(),
                request.form["role"].strip(),
                request.form["email"].strip(),
            ),
        )
        db.commit()
        return redirect(url_for("employees"))

    rows = db.execute("SELECT * FROM employees ORDER BY id DESC").fetchall()
    return render_template("employees.html", employees=rows)


@app.route("/projects", methods=["GET", "POST"])
def projects() -> str:
    db = get_db()
    if request.method == "POST":
        db.execute(
            "INSERT INTO projects(title, client, status) VALUES(?, ?, ?)",
            (
                request.form["title"].strip(),
                request.form["client"].strip(),
                request.form["status"],
            ),
        )
        db.commit()
        return redirect(url_for("projects"))

    rows = db.execute("SELECT * FROM projects ORDER BY id DESC").fetchall()
    return render_template("projects.html", projects=rows)


@app.route("/tasks", methods=["GET", "POST"])
def tasks() -> str:
    db = get_db()
    if request.method == "POST":
        db.execute(
            """
            INSERT INTO tasks(title, employee_id, project_id, due_date, status)
            VALUES(?, ?, ?, ?, ?)
            """,
            (
                request.form["title"].strip(),
                request.form.get("employee_id") or None,
                request.form.get("project_id") or None,
                request.form.get("due_date") or None,
                request.form["status"],
            ),
        )
        db.commit()
        return redirect(url_for("tasks"))

    rows = db.execute(
        """
        SELECT tasks.*, employees.name AS owner, projects.title AS project
        FROM tasks
        LEFT JOIN employees ON employees.id = tasks.employee_id
        LEFT JOIN projects ON projects.id = tasks.project_id
        ORDER BY tasks.id DESC
        """
    ).fetchall()
    employees_rows = db.execute("SELECT id, name FROM employees ORDER BY name").fetchall()
    project_rows = db.execute("SELECT id, title FROM projects ORDER BY title").fetchall()
    return render_template(
        "tasks.html",
        tasks=rows,
        employees=employees_rows,
        projects=project_rows,
    )


if __name__ == "__main__":
    init_db()
    app.run(host="0.0.0.0", port=8000, debug=True)
