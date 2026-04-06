from typing import Optional, List, Dict, Any
from datetime import datetime
from pydantic import BaseModel

class JobBase(BaseModel):
    file_name: str
    source_crs: str
    target_crs: str

class JobCreate(JobBase):
    pass

class Job(JobBase):
    id: int
    user_id: int
    row_count: int
    status: str
    created_at: datetime
    error_message: Optional[str] = None
    preview_data: Optional[List[Dict[str, Any]]] = None

    class Config:
        from_attributes = True
