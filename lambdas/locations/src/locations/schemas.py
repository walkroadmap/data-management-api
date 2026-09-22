from common.types import DefaultPydanticModel


class ImageRequestModel(DefaultPydanticModel):
    key: str
    memo: str


class TagRequestModel(DefaultPydanticModel):
    name: str
    memo: str
