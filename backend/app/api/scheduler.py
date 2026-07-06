from typing import List

from fastapi import APIRouter, HTTPException, status

from app.schemas.scheduler import JobInfo, SchedulerStatus
from app.services.jobs import reset_circuit_breaker
from app.services.scheduler import scheduler_manager

router = APIRouter()


@router.get("/jobs", response_model=List[JobInfo])
async def get_jobs():
    return scheduler_manager.get_jobs()


@router.get("/status", response_model=SchedulerStatus)
async def get_status():
    return scheduler_manager.get_status()


@router.post("/start", status_code=status.HTTP_200_OK)
async def start_scheduler():
    scheduler_manager.start()
    return {"status": "started"}


@router.post("/stop", status_code=status.HTTP_200_OK)
async def stop_scheduler():
    scheduler_manager.stop()
    return {"status": "stopped"}


@router.post("/pause", status_code=status.HTTP_200_OK)
async def pause_scheduler():
    scheduler_manager.pause()
    return {"status": "paused"}


@router.post("/resume", status_code=status.HTTP_200_OK)
async def resume_scheduler():
    scheduler_manager.resume()
    return {"status": "resumed"}


@router.post("/run/{job_id}", status_code=status.HTTP_200_OK)
async def run_job(job_id: str):
    try:
        await scheduler_manager.run_job_now(job_id)
        return {"status": f"job {job_id} scheduled for immediate execution"}
    except RuntimeError as e:
        raise HTTPException(status_code=409, detail=str(e))
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.post("/recover/{job_id}", status_code=status.HTTP_200_OK)
async def recover_job(job_id: str):
    reset_circuit_breaker(job_id)
    return {"status": f"circuit breaker reset for {job_id}"}
