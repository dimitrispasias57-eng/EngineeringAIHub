from typing import Literal

from pydantic import Field

from ..contracts import Output, Schema, Tool
from .transport import call


class Ask(Schema):
    question: str = Field(min_length=1, max_length=2000)
    engine: Literal["rules", "model"] = "rules"


class Reply(Schema):
    action: Literal["clarify", "note", "calculate", "unsupported"]
    answer: str
    engine: Literal["rules", "model"]


def execute(p):
    reply = Reply.model_validate(call("copilot", "/ask", p.model_dump(), timeout=65))
    links = [
        "http://127.0.0.1:8765/notes/" + file
        for file in ("energy.md", "heat-removal.md")
        if "(notes/" + file + ")" in reply.answer
    ]
    return Output(
        summary=reply.answer,
        citations=links,
        action=reply.action if reply.action in ("clarify", "unsupported") else "ok",
        details={"answer_type": reply.action, "engine": reply.engine},
    )


TOOL = Tool(
    "Engineering AI Copilot",
    "Cited explanations and electrical energy estimates",
    Ask,
    execute,
    "Local /ask contract",
    "Two bundled notes and constant-load energy. Re-submit the complete question after clarification.",
    "http://127.0.0.1:8765/docs",
)
