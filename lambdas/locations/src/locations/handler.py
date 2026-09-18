from typing import Dict, Any


def handler(event: Dict[str, Any], context: Any) -> Dict[str, Any]:
    method: str | None = event.get("requestContext", {}).get("http", {}).get("method")

    match method:
        case "GET":
            print("GET")
        case "POST":
            pass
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
