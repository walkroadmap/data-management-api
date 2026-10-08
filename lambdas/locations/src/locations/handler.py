from typing import Any, Dict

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
from common.http import RestAPIMethodForm, HttpMethod, response_serializer, restful
from locations.schemas import CreateLocationRequestBodyModel
from locations.service import request_create_location_to_sqs


logger = Logger()


@response_serializer
def post(event: HttpAPIGatewayProxyEventModel, context: LambdaContext, body: CreateLocationRequestBodyModel):
    sqs = SQSManager(config.SQS_URL)
    correlation_id = logger.get_correlation_id()
    request_create_location_to_sqs(sqs, correlation_id, body)
    return DefaultPydanticModel(), 202


@logger.inject_lambda_context(correlation_id_path=correlation_paths.API_GATEWAY_HTTP)
@LambdaEventParser.event_parser(model=HttpAPIGatewayProxyEventModel)
@restful(method_map={
    HttpMethod.POST: RestAPIMethodForm(
        body=CreateLocationRequestBodyModel,
        handler=post,
    )
})
def handler(event: HttpAPIGatewayProxyEventModel, context: LambdaContext):
    pass
