"""MySQL connection, tables and the demo companies."""

import csv
import os
from contextlib import contextmanager
from pathlib import Path

import mysql.connector
from werkzeug.security import generate_password_hash

COMPANIES_FILE = Path(__file__).parent / "data" / "companies.csv"

TABLES = (
    """
    CREATE TABLE IF NOT EXISTS userinfo (
        id INT AUTO_INCREMENT PRIMARY KEY,
        username VARCHAR(255) UNIQUE NOT NULL,
        password VARCHAR(255) NOT NULL,
        name VARCHAR(255) NOT NULL,
        email VARCHAR(255) UNIQUE NOT NULL,
        experience INT NOT NULL,
        designation VARCHAR(255) NOT NULL,
        skills TEXT NOT NULL
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS companies (
        company_id INT PRIMARY KEY,
        company_pwd VARCHAR(255) NOT NULL,
        company VARCHAR(255) NOT NULL,
        domain VARCHAR(255) NOT NULL
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS recommendations (
        rec_id INT AUTO_INCREMENT PRIMARY KEY,
        user_id INT NOT NULL,
        job_id INT NOT NULL,
        company_id INT NOT NULL,
        FOREIGN KEY (user_id) REFERENCES userinfo(id),
        FOREIGN KEY (company_id) REFERENCES companies(company_id)
    )
    """,
)


def _settings() -> dict:
    return {
        "host": os.getenv("DB_HOST", "localhost"),
        "port": int(os.getenv("DB_PORT", "3306")),
        "user": os.getenv("DB_USER", "root"),
        "password": os.getenv("DB_PASSWORD", ""),
    }


def _name() -> str:
    name = os.getenv("DB_NAME", "job_prediction")
    if not name.replace("_", "").isalnum():
        raise ValueError("DB_NAME may only contain letters, digits and underscores")
    return name


@contextmanager
def cursor():
    """Saves the changes at the end, or undoes them if something fails."""
    connection = mysql.connector.connect(database=_name(), **_settings())
    try:
        with connection.cursor(dictionary=True) as cur:
            yield cur
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def init_db() -> None:
    """Creates whatever is missing. Safe to run at every start."""
    connection = mysql.connector.connect(**_settings())
    try:
        with connection.cursor() as cur:
            cur.execute(f"CREATE DATABASE IF NOT EXISTS `{_name()}`")
    finally:
        connection.close()

    with cursor() as cur:
        for statement in TABLES:
            cur.execute(statement)
        cur.execute("SELECT company_id, company_pwd FROM companies")
        existing = cur.fetchall()

        if not existing:
            with COMPANIES_FILE.open(newline="", encoding="utf-8") as file:
                for row in csv.DictReader(file):
                    cur.execute(
                        "INSERT INTO companies (company_id, company_pwd, company, domain) VALUES (%s, %s, %s, %s)",
                        (row["company_id"], hash_password(row["demo_password"]), row["name"], row["domain"]),
                    )

        # Older versions stored the companies' passwords as plain text.
        for row in existing:
            if not row["company_pwd"].startswith(("scrypt:", "pbkdf2:")):
                cur.execute(
                    "UPDATE companies SET company_pwd = %s WHERE company_id = %s",
                    (hash_password(row["company_pwd"]), row["company_id"]),
                )


def hash_password(password: str) -> str:
    return generate_password_hash(password, method="scrypt")
