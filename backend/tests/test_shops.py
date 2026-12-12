from fastapi import Depends

from app.core.database import get_db
from app.schemas.shop import ShopCreate 
from app.models import User
from app.core.security import hash_password
from app.routes.shops import create_shop

CREDENTIALS = {"email": "owner@example.com", "password": "strongpass123"}

def auth_headers(client):
    client.post("/auth/register", json=CREDENTIALS)
    token = client.post("/auth/login", json=CREDENTIALS).json()["access_token"]
    return { "Authorization": f"Bearer {token}"}

def test_create_shop(client):
    response = client.post("/shops", json={"name": "Shop1"}, headers=auth_headers(client))

    assert response.status_code == 201
    assert response.json() == {"id":1, "name":"Shop1"}

def test_second_shop_returns_409(client):
    headers = auth_headers(client)
    client.post("/shops", json={"name": "Shop2"}, headers=headers)

    response = client.post("/shops", json={"name" : "Shop2"}, headers=headers)
    assert response.status_code == 409

def test_without_token_returns_401(client):
    assert client.post("/shops", json={"name" : "Shop1"}).status_code == 401

def test_shop_without_name_returns_422(client):
    headers = auth_headers(client)

    assert client.post("/shops", json={"name":""}, headers=headers).status_code == 422
    assert client.post("/shops", json={"name":"   "}, headers=headers).status_code == 422