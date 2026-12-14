from contextlib import contextmanager

import pytest
from fastapi import FastAPI, Depends
from fastapi.testclient import TestClient
from sqlalchemy import select

from app.main import app
from app.core.database import get_db
from app.core.deps import get_current_membership, require_shop_roles
from app.models import Membership
from app.models.membership import Role

CREDENTIALS = {"email": "owner@example.com", "password": "strongpass123"}

mini_app = FastAPI()

@mini_app.get("/whoami")
def whoami(membership: Membership = Depends(get_current_membership)):
    return {"shop_id": membership.shop_id, "role": membership.role}

@mini_app.get("/owner-only")
def owner_only(membership : Membership = Depends(require_shop_roles(Role.owner))):
    return {"role": membership.role}

@mini_app.get("/owner-analyst")
def owner_analyst(membership : Membership = Depends(require_shop_roles(Role.owner, Role.analyst))):
    return {"role": membership.role}

@mini_app.get("/all-roles")
def all_roles(membership : Membership = Depends(require_shop_roles(Role.owner, Role.analyst, Role.viewer))):
    return {"role": membership.role}

@mini_app.get("/shop/secret")
def shop_secret(membership: Membership = Depends(get_current_membership)):
    return {"secret" : f"This is the secret of this shop {membership.shop_id}"}

@pytest.fixture
def mini_client(client):
    mini_app.dependency_overrides[get_db] = app.dependency_overrides[get_db]
    with TestClient(mini_app) as c:
        yield c 
    mini_app.dependency_overrides.clear()

def auth_headers(client, email= CREDENTIALS["email"]):
    credentials = {**CREDENTIALS, "email":email}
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

def set_role(role):
    with contextmanager(app.dependency_overrides[get_db])() as db:
        membership = db.scalar(select(Membership))
        membership.role = role
        db.commit()

@pytest.mark.parametrize("path, role, expected", [
    ("/owner-only", Role.owner, 200),
    ("/owner-only", Role.analyst, 403),
    ("/owner-only", Role.viewer, 403),
    ("/owner-analyst", Role.owner, 200),
    ("/owner-analyst", Role.analyst, 200),
    ("/owner-analyst", Role.viewer, 403),
    ("/all-roles", Role.owner, 200),
    ("/all-roles", Role.analyst, 200),
    ("/all-roles", Role.viewer, 200),
])
def test_require_shop_roles(client, mini_client, path, role, expected):
    headers = auth_headers(client)
    client.post("/shops", json={"name": "MyShop"}, headers=headers)
    set_role(role)

    response = mini_client.get(path, headers=headers)

    assert response.status_code == expected
    if expected == 200:
        assert response.json() == {"role": role.value}

def test_require_shop_roles_needs_at_least_one_role():
    with pytest.raises(ValueError):
        require_shop_roles()

def test_shop_secret(client, mini_client):
    headers_a = auth_headers(client, email="a@exmaple.com")
    headers_b = auth_headers(client, email="b@exmaple.com")
    
    shop_a = client.post("/shops", json={"name": "MyShop"}, headers=headers_a).json()
    shop_b = client.post("/shops", json={"name": "MyShop"}, headers=headers_b).json()

    response_a = mini_client.get("/shop/secret", headers=headers_a)
    response_b = mini_client.get("/shop/secret", headers=headers_b)

    assert response_a.status_code == 200
    assert response_b.status_code == 200

    assert response_a.json() == {"secret" : f"This is the secret of this shop {shop_a['id']}"}
    assert response_b.json() == {"secret" : f"This is the secret of this shop {shop_b['id']}"}

def test_role_change_applies_to_the_same_token(client, mini_client):
    headers = auth_headers(client)
    client.post("/shops", json={"name": "MyShop"}, headers=headers)
    assert mini_client.get("/owner-only", headers=headers).status_code == 200

    set_role(Role.viewer)

    assert mini_client.get("/owner-only", headers=headers).status_code == 403
