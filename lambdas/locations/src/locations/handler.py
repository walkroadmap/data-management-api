from datetime import datetime

from typing import Dict, List

from common import (
    LambdaEventParser,
    LambdaContext,
    HttpAPIGatewayProxyEventModel,
    Logger,
    correlation_paths,
)
from common.config import config
from common.aws.sqs import SQSManager
from common.types import DefaultPydanticModel
from common.http import available_methods, HttpMethod, response_serializer
from locations.schemas import CreateLocationRequestBodyModel, ImageRequestModel, TagRequestModel
from locations.service import request_create_location_to_sqs


logger = Logger()


@response_serializer
@logger.inject_lambda_context(correlation_id_path=correlation_paths.API_GATEWAY_HTTP)
@available_methods(methods={HttpMethod.POST: CreateLocationRequestBodyModel})
@LambdaEventParser.event_parser(model=HttpAPIGatewayProxyEventModel)
def handler(event: HttpAPIGatewayProxyEventModel, context: LambdaContext, body: CreateLocationRequestBodyModel) -> Dict:
    # TODO DI 사용 여부 필요
    sqs = SQSManager(config.SQS_URL)
    correlation_id = logger.get_correlation_id()
    request_create_location_to_sqs(sqs, correlation_id, body)
    return DefaultPydanticModel(), 202
