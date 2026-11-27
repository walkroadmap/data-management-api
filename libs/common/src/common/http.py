from enum import StrEnum
from functools import wraps
from typing import Any, Dict, List, Tuple, Type
from collections.abc import Callable
from dataclasses import dataclass
from dataclasses import field as dataclass_field

from common import HttpAPIGatewayProxyEventModel, RestAPIGatewayProxyEventModel
from common.types import DefaultPydanticModel
from common.validation import to_korean_errors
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


type RestfulHandlerResponse = Tuple[DefaultPydanticModel, int]  # 응답모델, 상태코드


def serialize_response(response: DefaultPydanticModel, status_code: int) -> Dict:
    try:
        body = response.model_dump_json(by_alias=True)
    except PydanticSerializationError as e:
        return _build_response(
            500,
            DefaultErrorResponseModel(
                error_code="RESPONSE-SERIALIZE-FAILED",
                message=f"응답 포맷 직렬화 실패: {str(e)}"
            ).model_dump_json(by_alias=True)
        )
    return _build_response(status_code, body)


@dataclass
class RestAPIMethodForm:
    handler: Callable[..., RestfulHandlerResponse]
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
                error = DefaultErrorResponseModel(error_code="METHOD-IS-NOT-ALLOWED")
                return serialize_response(error, 405)

            # body 및 param 파싱
            try:
                if form.body:
                    kwargs["body"] = form.body.model_validate_json(event.body)
                if form.param:
                    kwargs["params"] = {} # TODO 파라미터 필요 시 추가 구현 예정
            except ValidationError as e:
                error = DefaultErrorResponseModel(
                    error_code="VALIDATION-ERROR"
                    ,message=to_korean_errors(e)
                )
                return serialize_response(error, 400)

            response, status_code = form.handler(*args, **kwargs)
            return serialize_response(response, status_code)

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
