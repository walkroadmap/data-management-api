from datetime import datetime
from typing import List

from common.types import DefaultPydanticModel
from pydantic import Field


class ImageRequestModel(DefaultPydanticModel):
    key: str
    memo: str


class TagRequestModel(DefaultPydanticModel):
    name: str
    memo: str


class CreateLocationRequestBodyModel(DefaultPydanticModel):
    latitude: float
    longitude: float
    elevation_m: float = Field(alias="elevationM")
    name: str
    memo: str | None = Field(default=None)
    collected_at: datetime | None = Field(alias="collectedAt", default=None)
    images: List[ImageRequestModel]
    tags: List[TagRequestModel]
