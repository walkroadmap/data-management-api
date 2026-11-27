from enum import StrEnum
from functools import wraps
from typing import Any, Callable, Dict, List, Type
from dataclasses import dataclass
from dataclasses import field as dataclass_field

from common import HttpAPIGatewayProxyEventModel, RestAPIGatewayProxyEventModel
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


@dataclass
class RestAPIMethodForm:
    handler: Callable
    param: Type[DefaultPydanticModel] | None = dataclass_field(default=None)
    body: Type[DefaultPydanticModel] | None = dataclass_field(default=None)


def restful(method_map: Dict[HttpMethod, RestAPIMethodForm]):
    def decorator(func: Callable):
        @wraps(func)
        def wrapper(*args, **kwargs):
            event = args[0]

            # Method에 맞는 핸들러 함수 확인
            method = _get_http_method_from_raw_event(event)
            form = method_map.get(method)
            if not form:
                return DefaultErrorResponseModel(error_code="METHOD-IS-NOT-ALLOWED"), 405

            # body 및 param 파싱
            try:
                if form.body:
                    kwargs["body"] = form.body.model_validate_json(event.body)
                if form.param:
                    kwargs["params"] = {} # TODO 파라미터 필요 시 추가 구현 예정
            except ValidationError as e:
                errors = [
                    {
                        "fieldName": error["loc"][0],
                        "msg": error["msg"]
                    } for error in e.errors()
                ]
                return DefaultErrorResponseModel(error_code="VALIDAITON-ERROR",message=errors), 400

            return form.handler(*args, **kwargs)

        return wrapper
    return decorator


def _get_http_method_from_raw_event(event: HttpAPIGatewayProxyEventModel | RestAPIGatewayProxyEventModel) -> HttpMethod | None:
    try:
        if isinstance(event, HttpAPIGatewayProxyEventModel):
            return HttpMethod(event.requestContext.http.method)
        else:
            return HttpMethod(event.httpMethod)
    except ValueError:
        return None


def _build_response(status_code: int, body: str) -> Dict:
    return {
        "statusCode": status_code,
        "headers": {"Content-Type": "application/json"},
        "body": body,
        "isBase64Encoded": False,
    }
