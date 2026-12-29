from pydantic import BaseModel
from typing import Literal, Optional


class NoteInput(BaseModel):
    title: str
    content: str


class AgentResponse(BaseModel):
    action: Literal["TOOL", "OUTPUT"]
    tool: Optional[str] = None
    tool_input: str | NoteInput | None = None
    response: Optional[str] = None