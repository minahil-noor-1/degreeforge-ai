from typing import Literal
from pydantic import BaseModel, Field

ProviderId = Literal["groq", "openrouter", "ollama"]


class ChatTurn(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(min_length=1, max_length=4000)


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=4000)
    history: list[ChatTurn] = Field(default_factory=list, max_length=20)
    provider: ProviderId | None = None


class ChatResponse(BaseModel):
    reply: str
    provider: ProviderId
    model: str
    phase: str = "phase-6-memory"
    note: str = "General Copilot chat uses no retrieval. Use the agent endpoint for LangGraph tool routing; Persistent memory exists only in the separately enabled LangGraph agent workflow, not this general chat endpoint."
