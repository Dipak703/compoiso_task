import json
import logging
from collections.abc import AsyncIterator

import openai

from app.utils.llm.llm_base import AgentRun, EventSink, LLMError, T, ToolExecutor, ToolSpec, short

logger = logging.getLogger(__name__)


class OpenAIProvider:
    name = "openai"

    def __init__(self, api_key: str, model: str):
        self.client = openai.AsyncOpenAI(api_key=api_key)
        self.model = model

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
        tool_params: list[dict] = [{"type": "web_search"}]
        for tool in tools:
            tool_params.append(
                {
                    "type": "function",
                    "name": tool.name,
                    "description": tool.description,
                    "parameters": tool.parameters,
                    "strict": True,
                }
            )

        run = AgentRun(output=None)
        input_items: list[dict] = [{"role": "user", "content": prompt}]
        previous_response_id = None

        for turn in range(1, max_turns + 1):
            run.turns = turn
            try:
                response = await self.client.responses.parse(
                    model=self.model,
                    instructions=system,
                    input=input_items,
                    tools=tool_params,
                    text_format=output_model,
                    include=["web_search_call.action.sources"],
                    previous_response_id=previous_response_id,
                    max_tool_calls=12,
                )
            except openai.APIStatusError as exc:
                logger.warning("OpenAI API error %s: %s", exc.status_code, exc.message)
                raise LLMError(f"The model provider rejected the request (HTTP {exc.status_code})") from exc
            except openai.APIConnectionError as exc:
                raise LLMError("Could not reach the OpenAI API") from exc
            except openai.APIError as exc:
                logger.warning("OpenAI error: %s", exc.message)
                raise LLMError("The model provider returned an error") from exc

            calls = []
            for item in response.output:
                if item.type == "web_search_call":
                    await self._record_search(item, run, on_event)
                elif item.type == "function_call":
                    calls.append(item)
                elif item.type == "message":
                    self._record_citations(item, run)

            if not calls:
                if response.output_parsed is None:
                    raise LLMError("The model returned a guide that did not match the schema")

                run.output = response.output_parsed

                return run

            input_items = []
            for call in calls:
                try:
                    arguments = json.loads(call.arguments or "{}")
                    output = await execute_tool(call.name, arguments)
                except Exception as exc:
                    output = f"Tool error: {type(exc).__name__}: {exc}"

                input_items.append({"type": "function_call_output", "call_id": call.call_id, "output": output})

            previous_response_id = response.id

        raise LLMError(f"The agent did not finish within {max_turns} turns")

    async def chat_stream(self, *, system: str, messages: list[dict]) -> AsyncIterator[str]:
        try:
            async with self.client.responses.stream(model=self.model, instructions=system, input=messages) as stream:
                async for event in stream:
                    if event.type == "response.output_text.delta":
                        yield event.delta
        except openai.APIStatusError as exc:
            logger.warning("OpenAI API error %s: %s", exc.status_code, exc.message)
            raise LLMError(f"The model provider rejected the request (HTTP {exc.status_code})") from exc
        except openai.APIConnectionError as exc:
            raise LLMError("Could not reach the OpenAI API") from exc
        except openai.APIError as exc:
            # Errors sent inside an already-open stream arrive as a plain APIError
            logger.warning("OpenAI stream error: %s", exc.message)
            raise LLMError("The model provider stopped the answer with an error") from exc

    async def _record_search(self, item, run: AgentRun, on_event: EventSink) -> None:
        action = item.action
        if action.type != "search":
            return

        queries = action.queries or ([action.query] if action.query else [])
        for query in queries:
            await on_event({"type": "search", "query": short(query)})

        for source in action.sources or []:
            run.search_results.setdefault(source.url, "")

    def _record_citations(self, item, run: AgentRun) -> None:
        for part in item.content or []:
            for annotation in getattr(part, "annotations", None) or []:
                url = getattr(annotation, "url", "")
                if url:
                    run.search_results.setdefault(url, getattr(annotation, "title", "") or "")
