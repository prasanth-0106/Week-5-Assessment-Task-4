from pydantic import BaseModel, Field


class SessionOut(BaseModel):
    session_id: str


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=2000)


class ChatResponse(BaseModel):
    session_id: str
    reply: str


class Message(BaseModel):
    role: str
    content: str


class MessagesOut(BaseModel):
    session_id: str
    messages: list[Message]
