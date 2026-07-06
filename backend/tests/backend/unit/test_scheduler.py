import pytest
import asyncio
from app.services.scheduler import scheduler_manager

@pytest.mark.asyncio
async def test_scheduler_lifecycle():
    # Setup
    await scheduler_manager.register_jobs()
    
    # Test status initial
    status = scheduler_manager.get_status()
    assert status.jobs_registered == 5
    
    # Test start
    scheduler_manager.start()
    assert scheduler_manager.get_status().running == True
    
    # Test pause
    scheduler_manager.pause()
    assert scheduler_manager.get_status().paused == True
    
    # Test resume
    scheduler_manager.resume()
    assert scheduler_manager.get_status().paused == False
    
    # Test run job now
    await scheduler_manager.run_job_now("linkedin_monitor")
    
    # Test stop
    scheduler_manager.stop()
    await asyncio.sleep(0.1)
    assert scheduler_manager.get_status().running == False

@pytest.mark.asyncio
async def test_scheduler_run_invalid_job():
    with pytest.raises(ValueError):
        await scheduler_manager.run_job_now("invalid_job_id")
