from dateutil import parser as dtparser
from scheduler import schedule_job, Job
from alert import show_flashing_window

def schedule_notification(notification_name : str, notification_time : str, tz : str | None = None) -> Job:
    try:
        dt = dtparser.parse(notification_time)
    except Exception as e:
        raise ValueError(f"Invalid datetime: {e}")


    job = schedule_job(show_flashing_window, notification_name, dt, tz , title=notification_name)
    return job