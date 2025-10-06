from pydantic import BaseModel, ConfigDict
from enum import Enum

class JobStatus(str, Enum):
    Uploaded = "uploaded"
    InProgress = "in_progress"
    Ready = "ready"



class JobInDb(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    video_id: int
    status:JobStatus


class VideoInput(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    original_name: str


class VideoInDb(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    original_name: str
    s3_path: str
    processed_path: list[str]
    jobs: list[JobInDb]