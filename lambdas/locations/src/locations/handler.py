from typing import Dict, Any
from common import LambdaEventParser
from common.http import BaseRestAPIRequestEvent


@LambdaEventParser.event_parser(model=BaseRestAPIRequestEvent)
def handler(event: BaseRestAPIRequestEvent, context: Any) -> Dict:

    match event.http_method:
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
