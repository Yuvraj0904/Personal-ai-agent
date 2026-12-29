from pydantic import BaseModel
from typing import Literal, Optional

class AgentResponse(BaseModel):
    action:Literal["TOOL","OUTPUT"]
    tool:Optional[str]=None
    tool_input:Optional[str]=None
    response:Optional[str]=None
    