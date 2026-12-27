import pytest
from fastapi.testclient import TestClient

from app.config import Settings, get_settings
from app.llm import get_llm
from app.main import app
from app.store import Store, get_store


@pytest.fixture
def settings():
    return Settings(api_keys=("key-one", "key-two"), openai_api_key="", model="test",
                    allowed_origins=(), max_history_tokens=100)


@pytest.fixture
def client(settings):
    store = Store()

    async def fake_llm(messages):
        return "Mocked reply"

    app.dependency_overrides[get_settings] = lambda: settings
    app.dependency_overrides[get_store] = lambda: store
    app.dependency_overrides[get_llm] = lambda: fake_llm
    yield TestClient(app)
    app.dependency_overrides.clear()


@pytest.fixture
def auth():
    return {"x-api-key": "key-one"}


@pytest.fixture
def chat_url(client, auth):
    session_id = client.post("/sessions", headers=auth).json()["session_id"]
    return f"/sessions/{session_id}/chat"
