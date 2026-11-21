"""Tests for the bearer-token guard on the note write endpoint."""

import asyncio

import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr

from src import main
from src.db import ActivityStore

NOTE = {"content": "Hello fediverse"}
KEY = "correct-key"


@pytest.fixture
def store(tmp_path: pytest.TempPathFactory, monkeypatch: pytest.MonkeyPatch) -> ActivityStore:
    """Replace the service store with an empty store in a temporary directory."""
    temp_store = ActivityStore(str(tmp_path / "events.db"))
    asyncio.run(temp_store.initialize())
    monkeypatch.setattr(main, "store", temp_store)
    return temp_store


@pytest.fixture
def client(store: ActivityStore) -> TestClient:
    """Return a client that does not run the lifespan, so no harvester starts."""
    return TestClient(main.app)


@pytest.mark.parametrize("headers", [{}, {"Authorization": "Bearer anything"}])
def test_unset_key_rejects_write_and_stores_nothing(
    client: TestClient,
    store: ActivityStore,
    monkeypatch: pytest.MonkeyPatch,
    headers: dict[str, str],
) -> None:
    """Without NOTE_API_KEY the service refuses every note write."""
    monkeypatch.setattr(main, "NOTE_API_KEY", SecretStr(""))

    response = client.post("/api/notes", json=NOTE, headers=headers)

    assert response.status_code == 503
    assert asyncio.run(store.count()) == 0


@pytest.mark.parametrize(
    "headers",
    [
        {},
        {"Authorization": "Bearer wrong-key"},
        {"Authorization": f"Bearer {KEY}-extra"},
        {"Authorization": f"Basic {KEY}"},
        {"Authorization": b"Bearer caf\xe9"},
    ],
    ids=["missing", "wrong", "longer", "other-scheme", "non-ascii"],
)
def test_missing_or_wrong_token_returns_401_and_stores_nothing(
    client: TestClient,
    store: ActivityStore,
    monkeypatch: pytest.MonkeyPatch,
    headers: dict[str, str | bytes],
) -> None:
    """With NOTE_API_KEY set, a write without the correct bearer token fails."""
    monkeypatch.setattr(main, "NOTE_API_KEY", SecretStr(KEY))

    response = client.post("/api/notes", json=NOTE, headers=headers)

    assert response.status_code == 401
    assert response.headers["www-authenticate"] == "Bearer"
    assert asyncio.run(store.count()) == 0


def test_key_in_body_does_not_authenticate(
    client: TestClient, store: ActivityStore, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The service reads the key only from the Authorization header."""
    monkeypatch.setattr(main, "NOTE_API_KEY", SecretStr(KEY))

    response = client.post("/api/notes", json={**NOTE, "api_key": KEY})

    assert response.status_code == 401
    assert asyncio.run(store.count()) == 0


def test_correct_token_creates_note(
    client: TestClient, store: ActivityStore, monkeypatch: pytest.MonkeyPatch
) -> None:
    """With the correct bearer token the service stores the note."""
    monkeypatch.setattr(main, "NOTE_API_KEY", SecretStr(KEY))

    response = client.post("/api/notes", json=NOTE, headers={"Authorization": f"Bearer {KEY}"})

    assert response.status_code == 200
    stored = asyncio.run(store.get_recent(limit=10))
    assert [item.content for item in stored] == [NOTE["content"]]
    assert stored[0].id == response.json()["id"]
