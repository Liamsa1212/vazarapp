from typing import Callable, Any
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.jobstores.memory import MemoryJobStore
from datetime import datetime
import pytz
import time
from .models import Job

scheduler = BackgroundScheduler(jobstores={"default": MemoryJobStore()})
scheduler.start()


def schedule_job(job: Callable[..., Any], job_name: str, job_time: datetime, tz: str | None = None, *args: Any,
                 **kwargs: Any) -> Job:
    if job_time.tzinfo is None:
        if tz:
            job_time = pytz.timezone(tz).localize(job_time)
        else:
            job_time = job_time.replace(tzinfo=datetime.now().astimezone().tzinfo)

    if job_time <= datetime.now(job_time.tzinfo):
        raise ValueError("Time must be in the future")

    job_id = f"job_{job_name}_{int(time.time())}"

    scheduler.add_job(
        job,
        name=job_name,
        run_date=job_time.astimezone(pytz.utc),
        args=args,
        kwargs=kwargs,
        id=job_id,
    )

    return Job(name=job_name, job_id=job_id, job_time=job_time.isoformat())


def get_jobs() -> list[Job]:
    jobs = scheduler.get_jobs()
    jobs = [Job(name=j.name, job_time=str(j.next_run_time), job_id=j.id) for j in jobs]
    return jobs