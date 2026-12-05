from typing import Literal

from pydantic import BaseModel, Field, HttpUrl


Tone = Literal["professional", "investor", "recruiting", "witty"]


class BrochureRequest(BaseModel):
    company_name: str = Field(min_length=1, max_length=120)
    url: HttpUrl
    tone: Tone = "professional"


class LinkItem(BaseModel):
    type: str
    url: str


class LinkSelection(BaseModel):
    links: list[LinkItem]
