from fastapi import APIRouter

from app.modules.guides import guides_service
from app.utils.llm.llm_factory import available_providers

router = APIRouter()


@router.get("/health")
async def ctrl_health():
    return {
        "status": "ok",
        "storage": guides_service.state.store.name,
        "library_guides": len(guides_service.state.library),
        "providers": [provider["name"] for provider in available_providers()],
    }
