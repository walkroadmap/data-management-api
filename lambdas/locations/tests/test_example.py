from locations.handler import handler
from common.http import BaseRestAPIRequestEvent
from common.testing import LambdaContextMock


def test_handler_returns_ok():
    event = BaseRestAPIRequestEvent.model_validate({
        "resource": "resource",
        "httpMethod": "GET",
        "headers": {},
        "queryStringParameters": {},
        "pathParameters": {},
        "requestContext": {
            "accountId": "1",
            "apiId": "app",
            "requestId": "req",
            "stage": "dev",
            "body": "hello world",
            "isBase64Encoded": False,
        }
    })

    response = handler(event, LambdaContextMock("example-testing"))

    assert response["statusCode"] == 200
    assert response["body"] == "hello world"
