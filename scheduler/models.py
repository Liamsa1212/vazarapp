from enum import Enum
from pydantic import BaseModel


class Job(BaseModel):
    name: str
    job_time: str
    job_id: str