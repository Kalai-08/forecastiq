CREDENTIALS = {"email": "owner@example.com", "password": "strongpassword123"}

def auth_headers(client, email = CREDENTIALS["email"]):
    credentials = {**CREDENTIALS, "email": email}
    client.post("/auth/register", json=credentials)
    token = client.post("/auth/login", json=credentials).json()["access_token"]
    return {"Authorization" : f"Bearer {token}"}

def test_my_shop_returns_shop_and_role(client):
    headers = auth_headers(client)
    client.post("/shops", json={"name": "Myshop"}, headers=headers)

    response = client.get("/shops/me", headers=headers)

    assert response.status_code == 200
    assert response.json() == {"shop": {"id": 1, "name": "Myshop"}, "role": "owner"}

def test_my_shop_without_shop_returns_404(client):
    headers = auth_headers(client)
    response = client.get("/shops/me", headers=headers)
    assert response.status_code == 404

def test_my_shop_without_token_returns_401(client):
    response = client.get("/shops/me")
    assert response.status_code == 401

def test_each_user_sees_only_own_shop(client):
    headers_a = auth_headers(client, "a@example.com")
    headers_b = auth_headers(client, "b@example.com")
    client.post("/shops", json={"name": "ShopA"}, headers = headers_a)
    client.post("/shops", json={"name": "ShopB"}, headers = headers_b)

    shop_a = client.get("/shops/me", headers=headers_a).json()["shop"]
    shop_b = client.get("/shops/me", headers=headers_b).json()["shop"]

    assert shop_a["name"] == "ShopA"
    assert shop_b["name"] == "ShopB"

def test_client_supplied_shop_id_is_ignored(client):
    headers_a = auth_headers(client, "a@example.com")
    headers_b = auth_headers(client, "b@example.com")
    shop_a = client.post("/shops", json={"name": "ShopA"}, headers=headers_a).json()
    # user B asks for user A's shop id while creating and while reading
    shop_b = client.post("/shops", json={"name": "ShopB", "shop_id": shop_a["id"]}, headers=headers_b).json()

    response = client.get("/shops/me", params={"shop_id": shop_a["id"]}, headers=headers_b)

    assert shop_b["id"] != shop_a["id"]
    assert response.json()["shop"] == shop_b
