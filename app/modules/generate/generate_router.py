import json

from fastapi import APIRouter, Request
from fastapi.responses import StreamingResponse

from app.core.http.api_response import ApiResponse
from app.core.templates import templates
from app.helpers.rate_limit_helper import client_ip
from app.modules.generate import generate_service
from app.modules.generate.generate_schemas import GenerateStartRequest
from app.modules.guides.guides_router import page_context

router = APIRouter()


@router.post("/generate/api_start")
async def ctrl_start(request: Request, body: GenerateStartRequest):
    data = await generate_service.fun_start(body, client_ip(request))

    return ApiResponse.created("Generation started", data)


@router.get("/generate/{run_id}")
async def ctrl_run_page(request: Request, run_id: str):
    run = generate_service.fun_get_run(run_id)
    context = await page_context(active_slug=None, run=run)

    return templates.TemplateResponse(request, "pages/generate.html", context)


def _resume_index(last_event_id: str | None) -> int:
    try:
        return int(last_event_id) + 1
    except (TypeError, ValueError):
        return 0


@router.get("/generate/{run_id}/events")
async def ctrl_run_events(request: Request, run_id: str):
    generate_service.fun_get_run(run_id)
    # EventSource sends Last-Event-ID when it reconnects; resume right after it
    start = _resume_index(request.headers.get("last-event-id"))

    async def event_stream():
        async for index, event in generate_service.fun_stream(run_id, start):
            if event is None:
                yield ": keep-alive\n\n"
                continue

            yield f"id: {index}\ndata: {json.dumps(event)}\n\n"

    headers = {"Cache-Control": "no-cache", "X-Accel-Buffering": "no"}

    return StreamingResponse(event_stream(), media_type="text/event-stream", headers=headers)
