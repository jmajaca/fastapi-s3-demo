from fastapi import APIRouter

router = APIRouter(prefix="/health")


@router.get("", summary="Health check endpoint")
async def health() -> dict[str, str]:
    return {"status": "UP"}
