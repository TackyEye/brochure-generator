from typing import Literal

from pydantic import BaseModel, HttpUrl


Tone = Literal["professional", "investor", "recruiting", "witty"]


class BrochureRequest(BaseModel):
    url: HttpUrl
    tone: Tone = "professional"


class LinkItem(BaseModel):
    type: str
    url: str


class LinkSelection(BaseModel):
    links: list[LinkItem]
