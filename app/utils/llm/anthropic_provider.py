import logging
from collections.abc import AsyncIterator

import anthropic

from app.utils.llm.llm_base import AgentRun, EventSink, LLMError, T, ToolExecutor, ToolSpec, short

logger = logging.getLogger(__name__)

FALLBACK_MODELS = {"claude-opus-5-5", "claude-opus-5", "claude-fable-5-2", "claude-fable-5-1", "claude-sonnet-5-5"}


class AnthropicProvider:
    name = "anthropic"

    def __init__(self, api_key: str, model: str, effort: str):
        self.client = anthropic.AsyncAnthropic(api_key=api_key)
        self.model = model
        self.effort = effort

    def _request_args(self, system: str, tools: list[ToolSpec], output_model: type[T]) -> dict:
        tool_params = [{"type": "web_search_20260209", "name": "web_search", "max_uses": 5}]
        for tool in tools:
            tool_params.append(
                {
                    "name": tool.name,
                    "description": tool.description,
                    "input_schema": tool.parameters,
                    "strict": True,
                }
            )

        args = {
            "model": self.model,
            "max_tokens": 64000,
            "system": system,
            "tools": tool_params,
            "cache_control": {"type": "ephemeral"},
            "output_config": {
                "effort": self.effort,
                "format": {"type": "json_schema", "schema": anthropic.transform_schema(output_model)},
            },
        }
        # A safety-classifier decline is retried server-side on Anthropic's recommended model
        if self.model in FALLBACK_MODELS:
            args["betas"] = ["server-side-fallback-2026-07-01"]
            args["fallbacks"] = "default"

        return args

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
        args = self._request_args(system, tools, output_model)
        messages: list[dict] = [{"role": "user", "content": prompt}]
        run = AgentRun(output=None)

        for turn in range(1, max_turns + 1):
            run.turns = turn
            try:
                async with self.client.beta.messages.stream(messages=messages, **args) as stream:
                    response = await stream.get_final_message()
            except anthropic.APIStatusError as exc:
                logger.warning("Anthropic API error %s: %s", exc.status_code, exc.message)
                raise LLMError(f"The model provider rejected the request (HTTP {exc.status_code})") from exc
            except anthropic.APIConnectionError as exc:
                raise LLMError("Could not reach the Anthropic API") from exc
            except anthropic.APIError as exc:
                logger.warning("Anthropic error: %s", exc.message)
                raise LLMError("The model provider returned an error") from exc

            if response.stop_reason == "refusal":
                raise LLMError("The model declined this request")

            if response.stop_reason == "max_tokens":
                raise LLMError("The model ran out of output tokens before finishing the guide")

            await self._emit_blocks(response.content, run, on_event)
            messages.append({"role": "assistant", "content": response.content})

            if response.stop_reason == "pause_turn":
                continue

            if response.stop_reason == "tool_use":
                messages.append({"role": "user", "content": await self._run_tools(response.content, execute_tool)})
                continue

            text = "".join(block.text for block in response.content if block.type == "text")
            try:
                run.output = output_model.model_validate_json(text)
            except ValueError as exc:
                raise LLMError("The model returned a guide that did not match the schema") from exc

            return run

        raise LLMError(f"The agent did not finish within {max_turns} turns")

    async def chat_stream(self, *, system: str, messages: list[dict]) -> AsyncIterator[str]:
        args = {
            "model": self.model,
            "max_tokens": 4000,
            "system": system,
            "messages": messages,
            "output_config": {"effort": "low"},
        }
        if self.model in FALLBACK_MODELS:
            args["betas"] = ["server-side-fallback-2026-07-01"]
            args["fallbacks"] = "default"

        try:
            async with self.client.beta.messages.stream(**args) as stream:
                async for text in stream.text_stream:
                    yield text

                final = await stream.get_final_message()
        except anthropic.APIStatusError as exc:
            logger.warning("Anthropic API error %s: %s", exc.status_code, exc.message)
            raise LLMError(f"The model provider rejected the request (HTTP {exc.status_code})") from exc
        except anthropic.APIConnectionError as exc:
            raise LLMError("Could not reach the Anthropic API") from exc
        except anthropic.APIError as exc:
            # Errors sent inside an already-open stream arrive as a plain APIError
            logger.warning("Anthropic stream error: %s", exc.message)
            raise LLMError("The model provider stopped the answer with an error") from exc

        if final.stop_reason == "refusal":
            yield "\n\n(The model declined to answer this question.)"

    async def _emit_blocks(self, blocks: list, run: AgentRun, on_event: EventSink) -> None:
        for block in blocks:
            if block.type == "server_tool_use" and block.name == "web_search":
                query = (block.input or {}).get("query", "")
                await on_event({"type": "search", "query": query})
            elif block.type == "web_search_tool_result":
                if isinstance(block.content, list):
                    for result in block.content:
                        url = getattr(result, "url", "")
                        if url:
                            run.search_results[url] = getattr(result, "title", "") or ""
            elif block.type == "text" and block.text.strip() and not block.text.lstrip().startswith("{"):
                await on_event({"type": "note", "message": short(block.text)})

    async def _run_tools(self, blocks: list, execute_tool: ToolExecutor) -> list[dict]:
        results = []
        for block in blocks:
            if block.type != "tool_use":
                continue

            try:
                content = await execute_tool(block.name, dict(block.input or {}))
                results.append({"type": "tool_result", "tool_use_id": block.id, "content": content})
            except Exception as exc:
                results.append(
                    {
                        "type": "tool_result",
                        "tool_use_id": block.id,
                        "content": f"Tool error: {type(exc).__name__}: {exc}",
                        "is_error": True,
                    }
                )

        return results
