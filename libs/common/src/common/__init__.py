from aws_lambda_powertools.utilities import parser as LambdaEventParser
from aws_lambda_powertools.utilities.parser.models import APIGatewayProxyEventV2Model
from aws_lambda_powertools.utilities.parser.models import APIGatewayProxyEventModel
from aws_lambda_powertools.utilities.typing import LambdaContext


class HttpAPIGatewayProxyEventModel(APIGatewayProxyEventV2Model):
    body: str | None = None


class RestAPIGatewayProxyEventModel(APIGatewayProxyEventModel):
    body: str | None = None
