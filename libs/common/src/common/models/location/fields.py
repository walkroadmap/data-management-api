"""Location 요청 모델(API, worker)이 공유하는 필드 타입과 검증 규칙."""
from enum import StrEnum
from typing import Annotated

from pydantic import Field, StringConstraints


class LocationType(StrEnum):
    TEMPLE = "temple"           # 사찰
    WATERFALL = "waterfall"     # 폭포
    ROCK = "rock"               # 바위
    CAVE = "cave"               # 동굴
    GORGE = "gorge"             # 협곡
    OBSERVATORY = "observatory" # 전망대
    PEAK = "peak"               # 봉우리
    ETC = "etc"                 # 그외


# strict: bool, 숫자 문자열("33.5") 거부 / allow_inf_nan=False: NaN, 무한대 거부
Latitude = Annotated[float, Field(strict=True, ge=-90, le=90, allow_inf_nan=False)]
Longitude = Annotated[float, Field(strict=True, ge=-180, le=180, allow_inf_nan=False)]
ElevationM = Annotated[float, Field(strict=True, ge=0, allow_inf_nan=False)]

# 앞뒤 공백을 제거한 뒤 비어 있으면 거부
LocationName = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
