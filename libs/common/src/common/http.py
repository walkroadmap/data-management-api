from enum import StrEnum
from functools import wraps
from typing import Any, Callable, Dict, List, Type

from common.types import DefaultPydanticModel
from pydantic import  ValidationError, Field
from pydantic_core import PydanticSerializationError


class DefaultErrorResponseModel(DefaultPydanticModel):
    """표준 Error Response Format
    """
    error_code: str = Field(alias="errorCode")
    message: str | Dict | List | None = Field(default=None)


class HttpMethod(StrEnum):
    GET = "GET"
    POST = "POST"
    PATCH = "PATCH"
    PUT = "PUT"
    DELETE = "DELETE"


def response_serializer(func: Callable):
    """람다함수에서 dict가 아닌 pydantic과 int로 리턴할 경우, 이를 직렬화 해서 HTTP 응답으로 바꿔주는 데코레이터
    """
    @wraps(func)
    def wrapper(*args, **kwargs):
        result: Any = func(*args, **kwargs)

        if not (
            isinstance(result, tuple)
            and len(result) == 2
            and isinstance(result[0], DefaultPydanticModel)
            and isinstance(result[1], int)
        ):
            raise TypeError("Response format type error.")

        response, status_code = result
        try:
            body = response.model_dump_json(by_alias=True)
        except PydanticSerializationError as e:
            error = DefaultErrorResponseModel(
                error_code="RESPONSE-SERIALIZE-FAILED",
                message=f"응답 포맷 직렬화 실패: {str(e)}"
            )
            return _build_response(500, error.model_dump_json(by_alias=True))

        return _build_response(status_code, body)
    return wrapper


def available_methods(methods: Dict[HttpMethod, DefaultPydanticModel | None]):
    def decorator(func: Callable):
        @wraps(func)
        def wrapper(*args, **kwargs):
            event = args[0]
            method = _get_http_method_from_raw_event(event)

            if not method or (method not in methods.keys()):
                return DefaultErrorResponseModel(error_code="METHOD-IS-NOT-ALLOWED"), 405

            body_model = methods.get(method)
            if body_model:
                try:
                    parsed_body = _parse_body(event, body_model)
                except ValidationError as e: # 검증 실패
                    return DefaultErrorResponseModel(
                        error_code="REQUEST-VALIDATION-FAILED",
                        message=e.json()
                    ), 400
                except ValueError as e: # 파싱 실패
                    return DefaultErrorResponseModel(
                        error_code="REQUEST-PARSE-FAILED",
                        message="해당 body를 파싱할 수 없음"
                    ), 400

                kwargs["body"] = parsed_body

            return func(*args, **kwargs)
        return wrapper
    return decorator


def _get_http_method_from_raw_event(event: Dict) -> HttpMethod | None:
    method = _get_http_method_from_raw_event_as_httpapi(event)
    if method:
        return method
    return _get_http_method_from_raw_event_as_restapi(event)


def _get_http_method_from_raw_event_as_httpapi(event: Dict) -> HttpMethod | None:
    # APIGatewayProxyEventV2Model 참고
    request_context: Dict = event.get("requestContext", {})
    http: Dict = request_context.get("http", {})
    str_method: str = http.get("method", "")

    try:
        return HttpMethod(str_method)
    except ValueError:
        return None


def _get_http_method_from_raw_event_as_restapi(event: Dict) -> HttpMethod | None:
    # APIGatewayProxyEventModel 참고
    str_method = event.get("httpMethod")
    try:
        return HttpMethod(str_method)
    except ValueError:
        return None


def _parse_body(event: Dict, model: Type[DefaultPydanticModel]):
    # RestAPI, HttpAPI 둘다 최상위 루트에 "body"라는 key에 문자열로 되어 있다.
    raw_body = event.get("body", "")
    body = model.model_validate_json(raw_body)
    return body


def _build_response(status_code: int, body: str) -> Dict:
    return {
        "statusCode": status_code,
        "headers": {"Content-Type": "application/json"},
        "body": body,
        "isBase64Encoded": False,
    }
