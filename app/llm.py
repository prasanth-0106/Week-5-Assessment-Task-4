from fastapi import Depends
from openai import AsyncOpenAI, OpenAIError

from app.config import Settings, get_settings


class LLMError(Exception):
    pass


def get_llm(settings: Settings = Depends(get_settings)):
    async def ask(messages: list) -> str:
        if not settings.openai_api_key:
            return f"Mock reply to: {messages[-1]['content']}"
        options = {"model": settings.model, "messages": messages,
                   "max_completion_tokens": 1000}
        if settings.model.startswith("gpt-6"):
            options["reasoning_effort"] = "none"
        try:
            async with AsyncOpenAI(api_key=settings.openai_api_key, timeout=30) as client:
                response = await client.chat.completions.create(**options)
        except OpenAIError as error:
            raise LLMError(str(error)) from error
        return response.choices[0].message.content or ""

    return ask
