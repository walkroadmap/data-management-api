from datetime import datetime

from typing import Dict, List
from pydantic import Field

from common import (
    LambdaEventParser,
    LambdaContext,
    HttpAPIGatewayProxyEventModel,
    Logger,
    correlation_paths,
)
from common.types import DefaultPydanticModel
from common.http import available_methods, HttpMethod, response_serializer
from locations.schemas import ImageRequestModel, TagRequestModel


class _CreateLocationRequestBodyModel(DefaultPydanticModel):
    latitude: float
    longitude: float
    elevation_m: float = Field(alias="elevationM")
    name: str
    memo: str | None = Field(default=None)
    collected_at: datetime | None = Field(alias="collectedAt", default=None)
    images: List[ImageRequestModel]
    tags: List[TagRequestModel]


logger = Logger()


@response_serializer
@available_methods(methods={HttpMethod.POST: _CreateLocationRequestBodyModel})
@LambdaEventParser.event_parser(model=HttpAPIGatewayProxyEventModel)
@logger.inject_lambda_context(correlation_id_path=correlation_paths.API_GATEWAY_HTTP)
def handler(event: HttpAPIGatewayProxyEventModel, context: LambdaContext, body: _CreateLocationRequestBodyModel) -> Dict:
    return DefaultPydanticModel(), 202
