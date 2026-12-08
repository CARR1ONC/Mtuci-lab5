from importlib import import_module

import pytest
from fastapi.testclient import TestClient

from src.fake_db.database import Database
from src.main import app


USER_URL = "/api/v1/user"
EXISTING_USER = {
    "id": 1,
    "name": "Ivan Ivanov",
    "email": "i.i.ivanov@mail.com",
}


@pytest.fixture
def client(monkeypatch):
    user_module = import_module("src.routers.user")
    monkeypatch.setattr(user_module, "db", Database())
    with TestClient(app) as test_client:
        yield test_client


def test_get_existed_user(client: TestClient):
    response = client.get(USER_URL, params={"email": EXISTING_USER["email"]})

    assert response.status_code == 200
    assert response.json() == EXISTING_USER


def test_get_unexisted_user(client: TestClient):
    response = client.get(USER_URL, params={"email": "missing@example.com"})

    assert response.status_code == 404
    assert response.json() == {"detail": "User not found"}


def test_create_user_with_valid_email(client: TestClient):
    user = {"name": "Anna Smirnova", "email": "anna@example.com"}
    response = client.post(USER_URL, json=user)

    assert response.status_code == 201
    user_id = response.json()
    assert isinstance(user_id, int)
    assert user_id > EXISTING_USER["id"]

    stored = client.get(USER_URL, params={"email": user["email"]})
    assert stored.status_code == 200
    assert stored.json() == {"id": user_id, **user}


def test_create_user_with_invalid_email(client: TestClient):
    email = EXISTING_USER["email"]
    response = client.post(USER_URL, json={"name": "Duplicate", "email": email})

    assert response.status_code == 409
    assert response.json() == {"detail": "User with this email already exists"}

    stored = client.get(USER_URL, params={"email": email})
    assert stored.status_code == 200
    assert stored.json() == EXISTING_USER


def test_delete_user(client: TestClient):
    params = {"email": EXISTING_USER["email"]}
    response = client.delete(USER_URL, params=params)

    assert response.status_code == 204
    assert response.content == b""

    stored = client.get(USER_URL, params=params)
    assert stored.status_code == 404
    assert stored.json() == {"detail": "User not found"}
