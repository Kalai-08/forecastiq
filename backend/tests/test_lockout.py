CREDENTIALS = {"email":"test@example.com", "password":"strongpass123"}

def test_too_many_failed_attempts_return_429(client):
    assert client.post("/auth/register", json=CREDENTIALS).status_code == 201

    for _ in range(5):
        response = client.post("/auth/login", json={**CREDENTIALS, "password":"wrongpass123"})
        assert response.status_code == 401

    response = client.post("/auth/login", json=CREDENTIALS)
    assert response.status_code == 429
    assert int(response.headers["Retry-After"]) > 0

def test_boundary_login_return_200(client):
    assert client.post("/auth/register", json=CREDENTIALS).status_code == 201 

    for _ in range(4):
        response = client.post("/auth/login", json={**CREDENTIALS, "password":"wrongpass123"})
        assert response.status_code == 401 

    response = client.post("/auth/login", json=CREDENTIALS)
    assert response.status_code == 200

def test_too_many_failed_attempts_for_each_email(client):
    assert client.post("/auth/register", json=CREDENTIALS).status_code == 201  
    other = {**CREDENTIALS, "email":"test2@example.com"}
    assert client.post("/auth/register", json=other).status_code == 201 

    for _ in range(5):
        response = client.post("/auth/login", json={**CREDENTIALS, "password":"wrongpass123"})
        assert response.status_code == 401 

    assert client.post("/auth/login", json=CREDENTIALS).status_code == 429
    assert client.post("/auth/login", json=other).status_code == 200

def test_unknown_email_is_locked_too(client):
    ghost = {"email": "ghost@example.com", "password": "strongpass123"}

    for _ in range(5):
        response = client.post("/auth/login", json=ghost)
        assert response.status_code == 401

    response = client.post("/auth/login", json=ghost)
    assert response.status_code == 429
    assert int(response.headers["Retry-After"]) > 0
