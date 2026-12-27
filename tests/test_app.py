import asyncio

from app.llm import LLMError, get_llm
from app.main import app


def test_health_is_public(client):
    assert client.get("/health").status_code == 200


def test_missing_key_is_401(client):
    response = client.post("/sessions")
    assert response.status_code == 401
    assert response.json()["error"]["code"] == 401


def test_wrong_key_is_403(client):
    assert client.post("/sessions", headers={"x-api-key": "bad"}).status_code == 403


def test_chat_and_messages(client, auth, chat_url):
    response = client.post(chat_url, json={"message": "Hi"}, headers=auth)
    assert response.json()["reply"] == "Mocked reply"
    messages = client.get(chat_url.replace("/chat", "/messages"), headers=auth).json()
    assert [m["role"] for m in messages["messages"]] == ["user", "assistant"]


def test_empty_and_too_long_message_are_422(client, auth, chat_url):
    for message in ("", "a" * 2001):
        response = client.post(chat_url, json={"message": message}, headers=auth)
        assert response.status_code == 422
        assert response.json()["error"]["message"] == "Validation failed"


def test_unknown_or_foreign_session_is_404(client, auth, chat_url):
    assert client.get("/sessions/nope/messages", headers=auth).status_code == 404
    other = {"x-api-key": "key-two"}
    assert client.post(chat_url, json={"message": "Hi"}, headers=other).status_code == 404


def test_token_limit_is_413(client, auth, chat_url):
    response = client.post(chat_url, json={"message": "a" * 1000}, headers=auth)
    assert response.status_code == 413


def test_llm_failure_is_502_and_nothing_is_saved(client, auth, chat_url):
    async def broken(messages):
        raise LLMError("internal detail")

    app.dependency_overrides[get_llm] = lambda: broken
    response = client.post(chat_url, json={"message": "Hi"}, headers=auth)
    assert response.status_code == 502
    assert "internal detail" not in response.text
    messages = client.get(chat_url.replace("/chat", "/messages"), headers=auth).json()
    assert messages["messages"] == []


def test_default_llm_without_key_is_a_mock(settings):
    reply = asyncio.run(get_llm(settings)([{"role": "user", "content": "Hi"}]))
    assert reply == "Mock reply to: Hi"


def test_cors_allows_only_listed_origins(client):
    def preflight(origin):
        return client.options("/sessions", headers={
            "Origin": origin, "Access-Control-Request-Method": "POST"})

    for origin in ("http://localhost:3000", "http://localhost:5173"):
        assert preflight(origin).headers["access-control-allow-origin"] == origin
    assert "access-control-allow-origin" not in preflight("http://evil.example").headers
