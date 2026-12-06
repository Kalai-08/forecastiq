def test_health_returns_200(client):
    assert client.get("/health").status_code == 200

def test_health_returns_ok_body(client):
    assert client.get("/health").json() == {"status" :"ok"}