from collections.abc import AsyncIterator, Awaitable, Callable
from dataclasses import dataclass, field
from typing import Protocol, TypeVar

from pydantic import BaseModel

T = TypeVar("T", bound=BaseModel)

ToolExecutor = Callable[[str, dict], Awaitable[str]]
EventSink = Callable[[dict], Awaitable[None]]


class LLMError(Exception):
    pass


@dataclass
class ToolSpec:
    name: str
    description: str
    parameters: dict


@dataclass
class AgentRun:
    output: BaseModel
    search_results: dict[str, str] = field(default_factory=dict)
    turns: int = 0


class LLMProvider(Protocol):
    name: str
    model: str

    async def run_agent(
        self,
        *,
        system: str,
        prompt: str,
        tools: list[ToolSpec],
        execute_tool: ToolExecutor,
        output_model: type[T],
        on_event: EventSink,
        max_turns: int,
    ) -> AgentRun:
        """Run a tool loop with the provider's own web search plus our tools, ending in output_model."""
        ...

    def chat_stream(self, *, system: str, messages: list[dict]) -> AsyncIterator[str]:
        """Stream a plain-text answer to a short conversation, with no tools."""
        ...


def short(text: str, limit: int = 220) -> str:
    text = " ".join(text.split())
    if len(text) <= limit:
        return text

    return text[: limit - 1] + "…"
