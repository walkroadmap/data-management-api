from typing import List

import pytest
from pydantic import BaseModel, Field, ValidationError

from common.validation import KOREAN_MESSAGES, to_korean_errors


class _ItemModel(BaseModel):
    name: str


class _SampleModel(BaseModel):
    count: int = Field(le=10)
    items: List[_ItemModel] = Field(default_factory=list)


def _validation_error(data: dict) -> ValidationError:
    with pytest.raises(ValidationError) as exc_info:
        _SampleModel.model_validate(data)
    return exc_info.value


def test_returns_field_type_message_for_each_error():
    """에러마다 field / type / message 세 키를 가진 dict로 변환되고, 중첩 loc는 '.'으로 이어진다."""
    e = _validation_error({"count": 11, "items": [{}]})

    result = to_korean_errors(e)

    assert result == [
        {"field": "count", "type": "less_than_equal", "message": "10 이하여야 합니다."},
        {"field": "items.0.name", "type": "missing", "message": "필수 항목입니다."},
    ]


def test_type_in_korean_messages_uses_korean_template():
    """KOREAN_MESSAGES에 있는 type은 한글 템플릿에 ctx 값을 채운 메시지가 된다."""
    e = _validation_error({"count": 11})
    error_type = e.errors()[0]["type"]
    assert error_type in KOREAN_MESSAGES  # 전제: 번역이 있는 type

    result = to_korean_errors(e)

    assert result[0]["message"] == KOREAN_MESSAGES[error_type].format(le=10)


def test_type_not_in_korean_messages_uses_pydantic_message():
    """KOREAN_MESSAGES에 없는 type은 Pydantic 원문 메시지를 그대로 사용한다."""
    e = _validation_error({"count": "abc"})
    error = e.errors()[0]
    assert error["type"] not in KOREAN_MESSAGES  # 전제: 번역이 없는 type (int_parsing)

    result = to_korean_errors(e)

    assert result == [{"field": "count", "type": error["type"], "message": error["msg"]}]
