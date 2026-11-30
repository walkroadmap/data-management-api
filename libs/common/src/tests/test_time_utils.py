from datetime import datetime, timedelta, timezone

import pytest

from common.time_utils import KST, to_kst


# aware datetime끼리의 == 는 같은 순간이면 시간대가 달라도 True이므로,
# 시각(replace(tzinfo=None))과 오프셋(utcoffset())을 따로 비교한다.


def test_naive_datetime_attaches_kst_without_shifting():
    """시간대 없는 datetime은 한국시간으로 간주해 시각은 그대로 두고 KST만 붙인다."""
    result = to_kst(datetime(2026, 12, 1, 10, 30))

    assert result.replace(tzinfo=None) == datetime(2026, 12, 1, 10, 30)
    assert result.utcoffset() == timedelta(hours=9)


def test_naive_str_attaches_kst_without_shifting():
    """시간대 없는 ISO 문자열도 datetime과 동일하게 처리한다."""
    result = to_kst("2026-12-01T10:30:00")

    assert result.replace(tzinfo=None) == datetime(2026, 12, 1, 10, 30)
    assert result.utcoffset() == timedelta(hours=9)


@pytest.mark.parametrize(
    "value",
    [
        datetime(2026, 12, 1, 1, 30, tzinfo=timezone.utc),
        datetime(2026, 11, 30, 20, 30, tzinfo=timezone(timedelta(hours=-5))),  # 날짜가 바뀌는 경우
        datetime(2026, 12, 1, 10, 30, tzinfo=KST),
    ],
    ids=["utc", "utc-05:00", "kst"],
)
def test_aware_datetime_is_converted_to_kst(value: datetime):
    """시간대 있는 datetime은 같은 순간의 한국시간으로 변환한다."""
    result = to_kst(value)

    assert result.replace(tzinfo=None) == datetime(2026, 12, 1, 10, 30)
    assert result.utcoffset() == timedelta(hours=9)


def test_aware_str_is_converted_to_kst():
    """시간대 있는 ISO 문자열도 같은 순간의 한국시간으로 변환한다."""
    result = to_kst("2026-12-01T01:30:00+00:00")

    assert result.replace(tzinfo=None) == datetime(2026, 12, 1, 10, 30)
    assert result.utcoffset() == timedelta(hours=9)
