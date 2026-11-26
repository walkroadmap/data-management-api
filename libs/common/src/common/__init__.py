from aws_lambda_powertools.utilities import parser as LambdaEventParser
from aws_lambda_powertools.utilities.parser.models import APIGatewayProxyEventV2Model
from aws_lambda_powertools.utilities.parser.models import APIGatewayProxyEventModel
from aws_lambda_powertools.utilities.typing import LambdaContext
from aws_lambda_powertools.logging import Logger, correlation_paths

# sqs message를 받을 때 사용하는 모듈
from aws_lambda_powertools.utilities.batch import BatchProcessor, process_partial_response, EventType
from aws_lambda_powertools.utilities.data_classes.sqs_event import SQSRecord


class HttpAPIGatewayProxyEventModel(APIGatewayProxyEventV2Model):
    body: str | None = None


class RestAPIGatewayProxyEventModel(APIGatewayProxyEventModel):
    body: str | None = None
