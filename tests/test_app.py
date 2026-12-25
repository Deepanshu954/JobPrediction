"""These tests need MySQL. They use their own database, job_prediction_test."""

import os

import mysql.connector
import pytest

os.environ["DB_NAME"] = "job_prediction_test"

import database  # noqa: E402
from app import app  # noqa: E402

PERSON = {
    "username": "asha_rao", "password": "long-enough", "name": "Asha Rao", "email": "asha@example.com",
    "experience": "3", "designation": "Software Developer", "skills": "java, c++, sql",
}


@pytest.fixture(scope="module")
def test_database():
    try:
        connection = mysql.connector.connect(**database._settings())
    except mysql.connector.Error as error:
        if os.getenv("CI"):
            raise
        pytest.skip(f"MySQL is not running: {error}")
    with connection.cursor() as cur:
        cur.execute("DROP DATABASE IF EXISTS job_prediction_test")
    connection.close()
    database.init_db()


@pytest.fixture(autouse=True)
def no_people(test_database):
    with database.cursor() as cur:
        cur.execute("DELETE FROM recommendations")
        cur.execute("DELETE FROM userinfo")


@pytest.fixture
def client():
    return app.test_client()


def company_login(client, password="ibm"):
    return client.post("/recruiter_login", data={"companyid": "10018", "companypassword": password})


def test_signup_profile_and_recommendations(client):
    assert client.post("/signup", data=PERSON).status_code == 302
    assert b"java, c++, sql" in client.get("/profile").data
    assert client.get("/recommendations").data.count(b"<article>") == 10


def test_a_profile_is_only_shown_to_its_owner(client):
    client.post("/signup", data=PERSON)
    stranger = app.test_client()
    assert stranger.get("/profile").status_code == 302
    assert stranger.get("/view_profile/asha_rao").status_code == 404


def test_the_same_email_cannot_be_used_twice(client):
    client.post("/signup", data=PERSON)
    response = client.post("/signup", data=PERSON | {"username": "another_name"})
    assert response.status_code == 409
    assert b"already in use" in response.data


@pytest.mark.parametrize("change", [{"username": "a b"}, {"password": "short"}, {"experience": "-1"}, {"skills": ""}])
def test_signup_checks_the_form_on_the_server(client, change):
    assert client.post("/signup", data=PERSON | change).status_code == 400


def test_login_does_not_say_whether_a_username_exists(client):
    client.post("/signup", data=PERSON)
    wrong_password = client.post("/login", data={"username": "asha_rao", "password": "nope"})
    unknown_name = client.post("/login", data={"username": "nobody", "password": "nope"})
    assert wrong_password.status_code == unknown_name.status_code == 401
    assert wrong_password.data == unknown_name.data


def test_company_pages_need_a_company_login(client):
    client.post("/signup", data=PERSON)
    for page in ("/dashboard", "/job_postings", "/candidates"):
        assert client.get(page).status_code == 302
    assert company_login(client, "wrong").status_code == 401


def test_a_company_sees_people_who_match_its_jobs(client):
    client.post("/signup", data=PERSON)
    client.get("/recommendations")
    with database.cursor() as cur:
        cur.execute("UPDATE recommendations SET company_id = 10018 LIMIT 1")

    company = app.test_client()
    company_login(company)
    assert b"Asha Rao" in company.get("/candidates").data


def test_plain_text_passwords_of_older_versions_are_hashed():
    with database.cursor() as cur:
        cur.execute("UPDATE companies SET company_pwd = 'ibm' WHERE company_id = 10018")
    database.init_db()
    with database.cursor() as cur:
        cur.execute("SELECT company_pwd FROM companies WHERE company_id = 10018")
        assert cur.fetchone()["company_pwd"].startswith("scrypt:")
    assert company_login(app.test_client()).status_code == 302


def test_a_missing_database_gives_a_clear_page(client, monkeypatch):
    monkeypatch.setenv("DB_PORT", "1")
    response = client.post("/login", data={"username": "asha_rao", "password": "long-enough"})
    assert response.status_code == 503
