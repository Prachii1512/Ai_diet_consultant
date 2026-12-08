import pytest
from app import create_app
from app.config import Config
from app.extensions import db


class TestingConfig(Config):
    TESTING = True
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
    JWT_COOKIE_CSRF_PROTECT = False
    GEMINI_API_KEY = "test-key"


@pytest.fixture
def client():
    app = create_app(TestingConfig)
    with app.test_client() as c:
        yield c
    with app.app_context():
        db.drop_all()


REG = {"name": "Prachi", "email": "prachi@example.com",
       "password": "Strong123", "confirm_password": "Strong123"}


def test_register_logs_in_and_redirects_to_profile(client):
    r = client.post("/register", data=REG)
    assert r.status_code == 302 and r.headers["Location"].endswith("/profile")


def test_duplicate_email_rejected(client):
    client.post("/register", data=REG)
    client.post("/logout")
    r = client.post("/register", data=REG)
    assert r.status_code == 200 and b"already exists" in r.data


def test_weak_password_rejected(client):
    r = client.post("/register", data={**REG, "password": "abc", "confirm_password": "abc"})
    assert r.status_code == 200 and b"Password" in r.data


def test_wrong_password_rejected(client):
    client.post("/register", data=REG)
    client.post("/logout")
    r = client.post("/login", data={"email": REG["email"], "password": "Wrong123"})
    assert r.status_code == 200 and b"Invalid email or password" in r.data


def test_login_success(client):
    client.post("/register", data=REG)
    client.post("/logout")
    r = client.post("/login", data={"email": REG["email"], "password": REG["password"]})
    assert r.status_code == 302 and r.headers["Location"].endswith("/dashboard")


def test_dashboard_requires_login(client):
    r = client.get("/dashboard")
    assert r.status_code == 302 and r.headers["Location"].endswith("/login")


def test_dashboard_after_login(client):
    client.post("/register", data=REG)
    assert client.get("/dashboard").status_code == 200