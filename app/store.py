"""In-memory session store (cleared when the server restarts)."""
import asyncio
import uuid


class Session:
    def __init__(self, owner: str):
        self.owner = owner
        self.messages: list[dict] = []
        self.lock = asyncio.Lock()  # stops two requests mixing up one history


class Store:
    def __init__(self):
        self.sessions: dict[str, Session] = {}

    def create(self, owner: str) -> str:
        session_id = str(uuid.uuid4())
        self.sessions[session_id] = Session(owner)
        return session_id

    def get(self, session_id: str, owner: str):
        session = self.sessions.get(session_id)
        return session if session and session.owner == owner else None


store = Store()


def get_store() -> Store:
    return store
