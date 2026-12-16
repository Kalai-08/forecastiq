from contextlib import contextmanager
from pathlib import Path

from sqlalchemy import func, select

from app.core.database import get_db
from app.main import app
from app.models import Membership, Role, Sale

FIXTURES = Path(__file__).parent / "fixtures"


def make_user(client, email):
    creds = {"email": email, "password": "strongpass123"}
    client.post("/auth/register", json=creds)
    token = client.post("/auth/login", json=creds).json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def owner_with_shop(client, email="owner@example.com"):
    headers = make_user(client, email)
    client.post("/shops", json={"name": f"Shop of {email}"}, headers=headers)
    return headers


def upload(client, headers, name="good.csv", content=None):
    data = content if content is not None else (FIXTURES / name).read_bytes()
    return client.post("/uploads", files={"file": (name, data, "text/csv")}, headers=headers)


def count_sales(shop_id=None):
    with contextmanager(app.dependency_overrides[get_db])() as db:
        q = select(func.count()).select_from(Sale)
        if shop_id is not None:
            q = q.where(Sale.shop_id == shop_id)
        return db.scalar(q)


def test_good_file_is_saved(client):
    r = upload(client, owner_with_shop(client))
    assert r.status_code == 201
    assert r.json() == {"rows": 3, "inserted": 3, "updated": 0, "products": ["Bread", "Milk"]}
    assert count_sales() == 3


def test_reupload_does_not_double_count(client):
    headers = owner_with_shop(client)
    upload(client, headers)
    r = upload(client, headers)
    assert r.json()["inserted"] == 0
    assert count_sales() == 3


def test_reupload_with_changed_value_updates(client):
    headers = owner_with_shop(client)
    upload(client, headers)
    r = upload(client, headers, content=b"date,product,units_sold\n2025-01-01,Milk,99\n")
    assert r.json()["updated"] == 1 and r.json()["inserted"] == 0
    assert count_sales() == 3


def test_bad_file_returns_422_with_row_numbers_and_saves_nothing(client):
    r = upload(client, owner_with_shop(client), "bad.csv")
    assert r.status_code == 422
    assert [e["row"] for e in r.json()["detail"]["errors"]] == [3, 4, 5, 6]
    assert count_sales() == 0


def test_without_token_returns_401(client):
    r = client.post("/uploads", files={"file": ("good.csv", b"x", "text/csv")})
    assert r.status_code == 401


def test_user_without_shop_returns_403(client):
    assert upload(client, make_user(client, "noshop@example.com")).status_code == 403


def test_viewer_cannot_upload(client):
    owner_with_shop(client)
    viewer = make_user(client, "viewer@example.com")
    with contextmanager(app.dependency_overrides[get_db])() as db:
        db.add(Membership(user_id=2, shop_id=1, role=Role.viewer))
        db.commit()
    assert upload(client, viewer).status_code == 403
    assert count_sales() == 0


def test_non_csv_extension_rejected(client):
    r = upload(client, owner_with_shop(client), "data.txt", b"date,product,units_sold\n")
    assert r.status_code == 400


def test_header_only_file_rejected(client):
    r = upload(client, owner_with_shop(client), "empty.csv", b"date,product,units_sold\n")
    assert r.status_code == 400


def test_too_large_file_rejected(client, monkeypatch):
    monkeypatch.setattr("app.routes.uploads.MAX_BYTES", 20)
    assert upload(client, owner_with_shop(client)).status_code == 413


def test_each_shop_only_gets_its_own_rows(client):
    a = owner_with_shop(client, "a@example.com")
    b = owner_with_shop(client, "b@example.com")
    upload(client, a)
    upload(client, b)
    assert count_sales(shop_id=1) == 3
    assert count_sales(shop_id=2) == 3
    assert count_sales() == 6