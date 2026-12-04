import json

from fastapi import APIRouter, Request
from fastapi.responses import StreamingResponse

from app.helpers.rate_limit_helper import client_ip
from app.modules.chat import chat_service
from app.modules.chat.chat_schemas import ChatAskRequest

router = APIRouter()


@router.post("/chat/api_ask")
async def ctrl_ask(request: Request, body: ChatAskRequest):
    provider, system, messages = await chat_service.fun_prepare(body, client_ip(request))

    async def event_stream():
        async for event in chat_service.fun_stream_answer(provider, system, messages):
            yield f"data: {json.dumps(event)}\n\n"

    headers = {"Cache-Control": "no-cache", "X-Accel-Buffering": "no"}

    return StreamingResponse(event_stream(), media_type="text/event-stream", headers=headers)
