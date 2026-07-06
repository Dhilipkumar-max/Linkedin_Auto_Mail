from fastapi import APIRouter, HTTPException, status

from app.schemas.linkedin import LinkedInSessionHealth, ValidationResult
from app.services.linkedin.session import session_manager

router = APIRouter()


@router.get("/session", response_model=LinkedInSessionHealth)
async def get_session_health():
    return await session_manager.get_health()


@router.post("/session/start", status_code=status.HTTP_200_OK)
async def start_session():
    try:
        await session_manager.start_session()
        return {"status": "LinkedIn session started successfully."}
    except RuntimeError as e:
        raise HTTPException(status_code=409, detail=str(e))


@router.post("/session/stop", status_code=status.HTTP_200_OK)
async def stop_session():
    await session_manager.stop_session()
    return {"status": "LinkedIn session stopped successfully."}


@router.post("/session/validate", response_model=ValidationResult)
async def validate_session():
    try:
        return await session_manager.validate_session()
    except RuntimeError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/session/reload", status_code=status.HTTP_200_OK)
async def reload_session():
    try:
        await session_manager.reload_session()
        return {"status": "LinkedIn session reloaded successfully."}
    except RuntimeError as e:
        raise HTTPException(status_code=409, detail=str(e))


@router.delete("/session", status_code=status.HTTP_200_OK)
async def delete_session():
    await session_manager.delete_session()
    return {"status": "LinkedIn session and cookies deleted successfully."}
