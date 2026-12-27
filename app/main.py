from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.auth import verify_api_key
from app.config import Settings, get_settings
from app.llm import LLMError, get_llm
from app.schemas import ChatRequest, ChatResponse, MessagesOut, SessionOut
from app.store import Store, get_store

app = FastAPI(title="Secured Chat API")
app.add_middleware(
    CORSMiddleware,
    allow_origins=list(get_settings().allowed_origins),
    allow_methods=["GET", "POST"],
    allow_headers=["x-api-key", "content-type"],
)


def error_body(status: int, message: str, details=None) -> JSONResponse:
    """Every error has the same shape."""
    return JSONResponse(status_code=status, content={
        "error": {"code": status, "message": message, "details": details}})


@app.exception_handler(StarletteHTTPException)
async def http_error(request: Request, error: StarletteHTTPException):
    return error_body(error.status_code, error.detail)


@app.exception_handler(RequestValidationError)
async def validation_error(request: Request, error: RequestValidationError):
    details = [{"field": ".".join(map(str, e["loc"])), "message": e["msg"]}
               for e in error.errors()]
    return error_body(422, "Validation failed", details)


def estimate_tokens(messages: list) -> int:
    return sum(4 + len(m["content"].encode()) // 4 for m in messages)


def find_session(session_id: str, owner: str = Depends(verify_api_key),
                 store: Store = Depends(get_store)):
    session = store.get(session_id, owner)
    if session is None:
        raise HTTPException(404, "Session not found")
    return session


@app.get("/health")
async def health():
    return {"status": "ok"}


@app.post("/sessions", response_model=SessionOut, status_code=201)
async def create_session(owner: str = Depends(verify_api_key),
                         store: Store = Depends(get_store)):
    return SessionOut(session_id=store.create(owner))


@app.post("/sessions/{session_id}/chat", response_model=ChatResponse)
async def chat(session_id: str, body: ChatRequest, session=Depends(find_session),
               llm=Depends(get_llm), settings: Settings = Depends(get_settings)):
    async with session.lock:
        history = session.messages + [{"role": "user", "content": body.message}]
        if estimate_tokens(history) > settings.max_history_tokens:
            raise HTTPException(413, "Conversation too long, start a new session")
        try:
            reply = await llm(history)
        except LLMError:
            raise HTTPException(502, "LLM service failed")
        # Saved only after success, so a failed call leaves no half turn
        session.messages = history + [{"role": "assistant", "content": reply}]
    return ChatResponse(session_id=session_id, reply=reply)


@app.get("/sessions/{session_id}/messages", response_model=MessagesOut)
async def get_messages(session_id: str, session=Depends(find_session)):
    return MessagesOut(session_id=session_id, messages=session.messages)
