from typing import Dict, List

from pydantic import ValidationError


KOREAN_MESSAGES: Dict[str, str] = {
    "missing": "필수 항목입니다.",
    "float_type": "숫자여야 합니다.",
    "string_type": "문자열이어야 합니다.",
    "greater_than_equal": "{ge} 이상이어야 합니다.",
    "less_than_equal": "{le} 이하여야 합니다.",
    "string_too_short": "최소 {min_length}자 이상이어야 합니다.",
    "finite_number": "NaN이나 무한대는 허용되지 않습니다.",
    "enum": "{expected} 중 하나여야 합니다.",
    "timezone_naive": "시간대 정보가 없는 날짜/시간이어야 합니다.",
    "datetime_from_date_parsing": "날짜/시간 형식이 올바르지 않습니다.",
    "json_invalid": "JSON 형식이 올바르지 않습니다.",
}


def to_korean_errors(e: ValidationError) -> List[Dict]:
    result = []
    for err in e.errors():
        template = KOREAN_MESSAGES.get(err["type"])
        # 번역이 없는 type은 Pydantic 원문 메시지를 그대로 사용
        message = template.format(**err.get("ctx", {})) if template else err["msg"]
        result.append({
            "field": ".".join(str(x) for x in err["loc"]),   # 예: "images.0.key"
            "type": err["type"],
            "message": message,
        })
    return result
