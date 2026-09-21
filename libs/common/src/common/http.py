from functools import wraps
from typing import Any, Callable, Dict, List, Tuple, Type

from common.types import DefaultPydanticModel
from pydantic import ValidationError, Field
from pydantic_core import PydanticSerializationError


class DefaultErrorResponseModel(DefaultPydanticModel):
    """표준 Error Response Format
    """
    error_code: str = Field(alias="errorCode")
    message: str | Dict | List | None


def request_body_parser(model: Type[DefaultPydanticModel]):
    """Body 파싱하는 데코레이터
    """
    def decorator(func: Callable):
        @wraps(func)
        def wrapper(*args, **kwargs):
            event: Dict = args[0] if args else {}

            # RestAPI, HttpAPI 둘다 최상위 루트에 "body"라는 key에 문자열로 되어 있다.
            raw_body = event.get("body", "")

            # body 파싱 및 검증
            try:
                body = model.model_validate_json(raw_body) # 실패 시 ValidationError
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

            # handler 인자에 body 추가
            kwargs["body"] = body
            result = func(*args, **kwargs)

            return result
        return wrapper
    return decorator


def response_serializer(func: Callable):
    """람다함수에서 dict가 아닌 pydantic과 int로 리턴할 경우, 이를 직렬화 해서 HTTP 응답으로 바꿔주는 데코레이터
    """
    @wraps(func)
    def wrapper(*args, **kwargs):
        result: Any = func(*args, **kwargs)

        if not (
            isinstance(result, Tuple)
            and len(result) == 2
            and isinstance(result[0], DefaultPydanticModel)
            and isinstance(result[1], int)
        ):
            raise TypeError("Response format type error.")

        response, status_code = result
        try:
            serialized_response: Dict = response.model_dump(mode="json")
            serialized_response["statusCode"] = status_code
        except PydanticSerializationError as e:
            return {
                "statusCode": 400,
                "errorCode": "RESPONSE-SERIALIZE-FAILED",
                "message": f"응답 포맷 직렬화 실패: {str(e)}"
            }

        return serialized_response
    return wrapper
