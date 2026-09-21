from typing import Dict
from common import (
    LambdaEventParser,
    LambdaContext,
    HttpAPIGatewayProxyEventModel
)


@LambdaEventParser.event_parser(model=HttpAPIGatewayProxyEventModel)
def handler(event: HttpAPIGatewayProxyEventModel, context: LambdaContext) -> Dict:
    if event.requestContext.http.method != "POST":
        return {
            "statusCode": 400,
            "body": "error",
        }

    return {
        "statusCode": 200,
        "body": "hello world",
    }
