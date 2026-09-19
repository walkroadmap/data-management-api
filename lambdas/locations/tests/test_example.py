from locations.handler import handler
from common import HttpAPIGatewayProxyEventModel
from common.testing import LambdaContextMock


def test_handler_returns_ok():
    event = HttpAPIGatewayProxyEventModel.model_validate({
        "version": "2.0",
        "routeKey": "GET /locations",
        "rawPath": "/locations",
        "rawQueryString": "",
        "headers": {"content-type": "application/json"},
        "queryStringParameters": {},
        "pathParameters": {},
        "requestContext": {
            "accountId": "123456789012",
            "apiId": "app",
            "domainName": "app.execute-api.ap-northeast-2.amazonaws.com",
            "domainPrefix": "app",
            "requestId": "req",
            "routeKey": "GET /locations",
            "stage": "dev",
            "time": "19/Sep/2026:03:00:00 +0000",
            "timeEpoch": 1758250800000,
            "http": {
                "method": "GET",
                "path": "/locations",
                "protocol": "HTTP/1.1",
                "sourceIp": "203.0.113.1",
                "userAgent": "pytest",
            },
        },
        "body": "hello world",
        "isBase64Encoded": False,
    })

    response = handler(event, LambdaContextMock("example-testing"))

    assert response["statusCode"] == 200
    assert response["body"] == "hello world"
