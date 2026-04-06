from pydantic import BaseModel
from typing import Optional
from datetime import datetime

class DocBase(BaseModel):
    title: Optional[str] = None
    category: Optional[str] = None
    summary: Optional[str] = None
    keywords: Optional[str] = None

class DocUpdate(DocBase): pass

class DocResp(DocBase):
    id: int
    filename: str
    content_type: str
    size: int
    status: str
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True
