import pytest
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.user.constants import DUPLICATE_DETAIL, NOT_FOUND_DETAIL
from app.user.models import User

URL = "/users/"


async def test_health(client: AsyncClient):
    response = await client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


async def test_create_user(client: AsyncClient, db_session: AsyncSession):
    payload = {"username": "bob", "email": "bob@example.com"}

    response = await client.post(URL, json=payload)

    assert response.status_code == 201
    assert response.json()["username"] == "bob"
    assert response.json()["email"] == "bob@example.com"

    in_db = (await db_session.execute(select(User).where(User.username == "bob"))).scalar_one()
    assert in_db.email == "bob@example.com"


async def test_create_user_returns_id(client: AsyncClient):
    response = await client.post(URL, json={"username": "bob", "email": "bob@example.com"})
    body = response.json()
    assert isinstance(body["id"], int)

    # По id из ответа пользователя реально можно получить
    response = await client.get(f"{URL}{body['id']}")
    assert response.status_code == 200


@pytest.mark.parametrize(
    "payload",
    [
        {"username": "bob", "email": "not-an-email"},
        {"username": "bob"},
        {"email": "bob@example.com"},
        {},
    ],
    ids=["invalid-email", "no-email", "no-username", "empty"],
)
async def test_create_user_validation_error(client: AsyncClient, payload: dict):
    response = await client.post(URL, json=payload)
    assert response.status_code == 422


@pytest.mark.parametrize(
    "payload",
    [
        {"username": "alice", "email": "other@example.com"},
        {"username": "other", "email": "alice@example.com"},
    ],
    ids=["duplicate-username", "duplicate-email"],
)
async def test_create_user_duplicate(client: AsyncClient, user: User, payload: dict):
    response = await client.post(URL, json=payload)
    assert response.status_code == 409
    assert response.json() == {"detail": DUPLICATE_DETAIL}


async def test_create_user_after_duplicate_session_still_works(client: AsyncClient, user: User):
    await client.post(URL, json={"username": "alice", "email": "x@example.com"})

    response = await client.post(URL, json={"username": "carol", "email": "carol@example.com"})
    assert response.status_code == 201



async def test_get_user(client: AsyncClient, user: User):
    response = await client.get(f"{URL}{user.id}")

    assert response.status_code == 200
    assert response.json() == {"id": user.id, "username": "alice", "email": "alice@example.com"}


async def test_get_user_not_found(client: AsyncClient):
    response = await client.get(f"{URL}999999")

    assert response.status_code == 404
    assert response.json() == {"detail": NOT_FOUND_DETAIL}


async def test_get_user_invalid_id(client: AsyncClient):
    response = await client.get(f"{URL}abc")
    assert response.status_code == 422



async def test_update_user_partial(client: AsyncClient, user: User):
    response = await client.patch(f"{URL}{user.id}", json={"username": "alice2"})

    assert response.status_code == 200
    body = response.json()
    assert body["username"] == "alice2"
    assert body["email"] == "alice@example.com"


async def test_update_user_empty_body_returns_unchanged(client: AsyncClient, user: User):
    response = await client.patch(f"{URL}{user.id}", json={})

    assert response.status_code == 200
    assert response.json() == {"id": user.id, "username": "alice", "email": "alice@example.com"}


async def test_update_user_not_found(client: AsyncClient):
    response = await client.patch(f"{URL}999999", json={"username": "ghost"})
    assert response.status_code == 404


async def test_update_user_duplicate(client: AsyncClient, user: User):
    other = await client.post(URL, json={"username": "bob", "email": "bob@example.com"})

    response = await client.patch(f"{URL}{other.json()['id']}", json={"username": "alice"})
    assert response.status_code == 409


async def test_update_user_invalid_email(client: AsyncClient, user: User):
    response = await client.patch(f"{URL}{user.id}", json={"email": "broken"})
    assert response.status_code == 422



async def test_delete_user(client: AsyncClient, user: User):
    response = await client.delete(f"{URL}{user.id}")
    assert response.status_code == 204
    assert response.content == b""

    # Повторное получение — уже 404
    response = await client.get(f"{URL}{user.id}")
    assert response.status_code == 404


async def test_delete_user_not_found(client: AsyncClient):
    response = await client.delete(f"{URL}999999")
    assert response.status_code == 404



async def test_isolation_db_is_empty_between_tests(db_session: AsyncSession):
    users = (await db_session.execute(select(User))).scalars().all()
    assert users == []
