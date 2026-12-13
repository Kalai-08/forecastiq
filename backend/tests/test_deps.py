import pytest
from fastapi import FastAPI, Depends
from fastapi.testclient import TestClient

from app.main import app
from app.core.database import get_db
from app.core.deps import get_current_membership
from app.models import Membership

mini_app = FastAPI()

@mini_app.get("/whoami")
def whoami(membership: Membership = Depends(get_current_membership)):
    return {"shop_id": membership.shop_id, "role": membership.role}

@pytest.fixture
def mini_client(client):
    mini_app.dependency_overrides[get_db] = app.dependency_overrides[get_db]
    with TestClient(mini_app) as c:
        yield c 
    mini_app.dependency_overrides.clear()

def auth_headers(client):
    credentials = {"email": "owner@example.com", "password": "strongpass123"}
    client.post("/auth/register", json=credentials)
    token = client.post("/auth/login", json=credentials).json()["access_token"]
    return {"Authorization": f"Bearer {token}"}

def test_member_gets_shop_and_role(client, mini_client):
    headers = auth_headers(client)
    shop = client.post("/shops", json={"name": "MyShop"}, headers=headers).json()

    response = mini_client.get("/whoami", headers=headers)

    assert response.status_code == 200
    assert response.json() == {"shop_id": shop["id"], "role": "owner"}

def test_user_without_shop_gets_403(client, mini_client):
    response = mini_client.get("/whoami", headers=auth_headers(client))
    assert response.status_code == 403

def test_without_token_gets_401(mini_client):
    assert mini_client.get("/whoami").status_code == 401