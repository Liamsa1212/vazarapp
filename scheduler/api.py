from fastapi import APIRouter
from .models import Job
from .scheduler import get_jobs

router = APIRouter()

@router.get("/list_jobs", summary="Get all jobs")
def list_notifications_endpoint() -> list[Job]:
    return get_jobs()