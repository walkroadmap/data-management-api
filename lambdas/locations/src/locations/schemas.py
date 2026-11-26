from typing import List

from common.models.location.fields import ElevationM, Latitude, LocationName, LocationType, Longitude
from common.types import DefaultPydanticModel
from pydantic import Field, NaiveDatetime


class ImageRequestModel(DefaultPydanticModel):
    key: str
    memo: str


class TagRequestModel(DefaultPydanticModel):
    name: str
    memo: str


class CreateLocationRequestBodyModel(DefaultPydanticModel):
    latitude: Latitude
    longitude: Longitude
    elevation_m: ElevationM = Field(alias="elevationM")
    name: LocationName
    memo: str | None = Field(default=None)
    collected_at: NaiveDatetime | None = Field(alias="collectedAt", default=None)
    location_type: LocationType = Field(alias="locationType")
    land_address: str | None = Field(default=None, alias="landAddress")
    road_address: str | None = Field(default=None, alias="roadAddress")
    images: List[ImageRequestModel]
    tags: List[TagRequestModel]
