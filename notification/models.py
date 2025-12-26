from pydantic import BaseModel


class NotificationRequest(BaseModel):
    title: str
    time: str
    tz: str | None = None

class PopupNotificationRequest(BaseModel):
    msg: str