from fastapi import HTTPException, APIRouter
from scheduler import Job
from alert import show_flashing_window
from .models import NotificationRequest, PopupNotificationRequest
from .notifications import schedule_notification

router = APIRouter()

@router.post("/add_notification", summary="Add a new notification")
def notification_endpoint_endpoint(request : NotificationRequest) -> Job:
    try:
        return schedule_notification(request.title, request.time, request.tz)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/popup_notification", summary="Popup notification")
def popup_notification_endpoint(request : PopupNotificationRequest) -> None:
    show_flashing_window(request.msg)
