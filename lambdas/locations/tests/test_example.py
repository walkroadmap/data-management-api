from locations.handler import handler


def test_handler_returns_ok():
    event = {"requestContext": {"http": {"method": "GET"}}}

    response = handler(event, None)

    assert response["statusCode"] == 200
    assert response["body"] == "hello world"
