from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse, PlainTextResponse

from app.core.http.api_response import ApiResponse
from app.core.templates import templates
from app.modules.guides import guides_service
from app.modules.guides.guides_schemas import GuideSelectRequest
from app.utils.llm.llm_factory import available_providers

router = APIRouter()


async def page_context(**extra) -> dict:
    summaries = await guides_service.fun_select_all()

    return {
        "summaries": summaries,
        "groups": guides_service.group_by_difficulty(summaries),
        "providers": available_providers(),
        **extra,
    }


@router.get("/")
async def ctrl_home(request: Request):
    context = await page_context(active_slug=None)

    return templates.TemplateResponse(request, "pages/home.html", context)


@router.get("/start")
async def ctrl_start(request: Request):
    context = await page_context(active_slug=None, content=guides_service.fun_render_start_guide())

    return templates.TemplateResponse(request, "pages/start.html", context)


@router.get("/method")
async def ctrl_method(request: Request):
    context = await page_context(active_slug=None)

    return templates.TemplateResponse(request, "pages/method.html", context)


@router.get("/guides/{slug}.md")
async def ctrl_guide_markdown(slug: str):
    guide = await guides_service.fun_select(slug)

    return PlainTextResponse(guides_service.fun_render_markdown(guide), media_type="text/markdown; charset=utf-8")


@router.get("/guides/{slug}.json")
async def ctrl_guide_json(slug: str):
    guide = await guides_service.fun_select(slug)

    return JSONResponse(guide.model_dump(mode="json"))


@router.get("/guides/{slug}")
async def ctrl_guide_page(request: Request, slug: str):
    guide = await guides_service.fun_select(slug)
    context = await page_context(
        active_slug=slug,
        guide=guide,
        counts=guides_service.evidence_counts(guide),
        opened=guides_service.opened_urls(guide),
    )

    return templates.TemplateResponse(request, "pages/guide.html", context)


@router.post("/guides/api_selectall")
async def ctrl_select_all():
    data = await guides_service.fun_select_all()

    return ApiResponse.success("Guides fetched", data)


@router.post("/guides/api_select")
async def ctrl_select(body: GuideSelectRequest):
    data = await guides_service.fun_select(body.slug)

    return ApiResponse.success("Guide fetched", data)
