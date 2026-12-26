
from fastapi import Form, Response, UploadFile
from typing import Optional, List

from pydantic import BaseModel


class AddPayload(BaseModel):
    blog_id: str
    title: Optional[str] = None
    description: Optional[str] = None
    tags: List[str] = []
    thumbnail: Optional[UploadFile] = None
    thumbnail_alt: Optional[str] = None

class EditPayload(BaseModel):
    blog_id: str
    title: Optional[str] = None
    description: Optional[str] = None
    tags: List[str] = []
    thumbnail: Optional[UploadFile] = None
    thumbnail_alt: Optional[str] = None
