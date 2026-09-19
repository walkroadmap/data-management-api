import json
from typing import Dict
from common import (
    LambdaEventParser,
    LambdaContext,
    HttpAPIGatewayProxyEventModel
)


from pydantic import BaseModel


class LocationCreateRequestBody(BaseModel):
    name: str



@LambdaEventParser.event_parser(model=HttpAPIGatewayProxyEventModel)
def handler(event: HttpAPIGatewayProxyEventModel, context: LambdaContext) -> Dict:
    print("=== lambda context ===")
    print(f"function name: {context.function_name}")
    print(f"client context: {context.client_context}")

    match event.requestContext.http.method:
        case "GET":
            print("GET")
        case "POST":
            body = LocationCreateRequestBody.model_validate(json.loads(event.body))
            print(body.name)
        case "PUT":
            pass
        case "PATCH":
            pass
        case _:
            pass

    return {
        "statusCode": 200,
        "body": "hello world",
    }
