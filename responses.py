from pydantic import BaseModel
from typing import List, Optional

class Image(BaseModel):
    path: str
    alt: str = "Blog thumbnail"

class Product(BaseModel):
    img: Image
    name: str
    price: int
    link: str

class EditCardResponse(BaseModel):
    title: str
    description: str
    tags: List[str]
    publishDate: str
    img: Image
    products: Optional[List[Product]]


