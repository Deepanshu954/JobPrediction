"""Job Finder: job recommendations for applicants, and matching applicants for companies."""

import os
import re
import secrets
from functools import wraps

import mysql.connector
from dotenv import load_dotenv
from flask import Flask, flash, redirect, render_template, request, session, url_for
from mysql.connector import errorcode
from werkzeug.security import check_password_hash

from database import cursor, hash_password, init_db
from recommender import get_recommender

load_dotenv()

app = Flask(__name__)
# Signs the login cookie. Without a key of its own, the app makes one, and logins end at a restart.
app.secret_key = os.getenv("SECRET_KEY") or secrets.token_hex(32)
app.config.update(SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE="Lax")

USERNAME_RULE = re.compile(r"[A-Za-z][A-Za-z0-9_]{5,19}")


def applicant_only(view):
    @wraps(view)
    def checked(*args, **kwargs):
        if "user_id" not in session:
            return redirect(url_for("login"))
        return view(*args, **kwargs)

    return checked


def company_only(view):
    @wraps(view)
    def checked(*args, **kwargs):
        if "company_id" not in session:
            return redirect(url_for("recruiter_login"))
        return view(*args, **kwargs)

    return checked


@app.get("/")
def welcome():
    return render_template("welcome.html")


@app.get("/choice")
def choice():
    return render_template("choice.html")


@app.get("/logout")
def logout():
    session.clear()
    return redirect(url_for("welcome"))


# Applicants


@app.route("/signup", methods=["GET", "POST"])
def signup():
    if request.method == "GET":
        return render_template("signup.html", form={})

    form = {field: value.strip() for field, value in request.form.items() if field != "password"}
    password = request.form.get("password", "")
    problem = find_signup_problem(form, password)
    if problem:
        flash(problem)
        return render_template("signup.html", form=form), 400

    try:
        with cursor() as cur:
            cur.execute(
                """
                INSERT INTO userinfo (username, password, name, email, experience, designation, skills)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
                """,
                (
                    form["username"], hash_password(password), form["name"], form["email"],
                    int(form["experience"]), form["designation"], form["skills"],
                ),
            )
            user_id = cur.lastrowid
    except mysql.connector.IntegrityError as error:
        if error.errno != errorcode.ER_DUP_ENTRY:
            raise
        flash("This username or email address is already in use.")
        return render_template("signup.html", form=form), 409

    session.clear()
    session["user_id"] = user_id
    return redirect(url_for("profile"))


def find_signup_problem(form: dict, password: str) -> str | None:
    if not all(form.get(field) for field in ("username", "name", "email", "experience", "designation", "skills")):
        return "Please fill in every field."
    if not USERNAME_RULE.fullmatch(form["username"]):
        return "The username needs 6 to 20 letters, digits or underscores, and starts with a letter."
    if len(password) < 8:
        return "The password needs at least 8 characters."
    if "@" not in form["email"]:
        return "Please enter a valid email address."
    if not (form["experience"].isascii() and form["experience"].isdigit() and int(form["experience"]) <= 60):
        return "Please enter your experience in full years."
    return None


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "GET":
        return render_template("login.html")

    with cursor() as cur:
        cur.execute("SELECT id, password FROM userinfo WHERE username = %s", (request.form.get("username", ""),))
        user = cur.fetchone()

    # One message for both cases, so nobody can find out which usernames exist.
    if user is None or not check_password_hash(user["password"], request.form.get("password", "")):
        flash("The username or password is wrong.")
        return render_template("login.html"), 401

    session.clear()
    session["user_id"] = user["id"]
    return redirect(url_for("profile"))


@app.get("/profile")
@applicant_only
def profile():
    user = load_user()
    return render_template("profile.html", user=user) if user else redirect(url_for("logout"))


@app.get("/recommendations")
@applicant_only
def recommendations():
    user = load_user()
    if user is None:
        return redirect(url_for("logout"))

    jobs = get_recommender().recommend(user["skills"], user["designation"], user["experience"])
    with cursor() as cur:
        cur.execute("SELECT company_id, company, domain FROM companies")
        companies = {row["company_id"]: row for row in cur.fetchall()}

        # Companies see the applicants whose latest results include one of their jobs.
        cur.execute("DELETE FROM recommendations WHERE user_id = %s", (user["id"],))
        for job in jobs:
            if job["company id"] in companies:
                cur.execute(
                    "INSERT INTO recommendations (user_id, job_id, company_id) VALUES (%s, %s, %s)",
                    (user["id"], job["job id"], job["company id"]),
                )
    return render_template("recommendations.html", jobs=jobs, companies=companies)


def load_user() -> dict | None:
    with cursor() as cur:
        cur.execute(
            "SELECT id, username, name, email, experience, designation, skills FROM userinfo WHERE id = %s",
            (session["user_id"],),
        )
        return cur.fetchone()


# Companies


@app.route("/recruiter_login", methods=["GET", "POST"])
def recruiter_login():
    if request.method == "GET":
        return render_template("recruiter_login.html")

    with cursor() as cur:
        cur.execute(
            "SELECT company_id, company_pwd, company, domain FROM companies WHERE company_id = %s",
            (request.form.get("companyid", ""),),
        )
        company = cur.fetchone()

    if company is None or not check_password_hash(company["company_pwd"], request.form.get("companypassword", "")):
        flash("The company ID or password is wrong.")
        return render_template("recruiter_login.html"), 401

    session.clear()
    session.update(company_id=company["company_id"], company=company["company"], domain=company["domain"])
    return redirect(url_for("dashboard"))


@app.get("/dashboard")
@company_only
def dashboard():
    return render_template("dashboard.html", company=session["company"], domain=session["domain"])


@app.get("/job_postings")
@company_only
def job_postings():
    jobs = get_recommender().jobs_of(session["company_id"])
    return render_template("job_postings.html", jobs=jobs, company=session["company"])


@app.get("/candidates")
@company_only
def candidates():
    with cursor() as cur:
        cur.execute(
            """
            SELECT u.name, u.email, u.experience, u.designation, u.skills, r.job_id
            FROM recommendations r
            JOIN userinfo u ON r.user_id = u.id
            WHERE r.company_id = %s
            ORDER BY r.rec_id DESC
            """,
            (session["company_id"],),
        )
        return render_template("candidates.html", candidates=cur.fetchall())


@app.errorhandler(mysql.connector.Error)
def database_problem(error):
    app.logger.error("Database problem: %s", error)
    return render_template("error.html"), 503


if __name__ == "__main__":
    init_db()
    app.run(host="127.0.0.1", port=int(os.getenv("PORT", "5000")), debug=os.getenv("FLASK_DEBUG") == "1")
