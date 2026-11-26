from datetime import datetime, timedelta, timezone


KST = timezone(timedelta(hours=9), "KST")


def to_kst(value: datetime | str | None) -> datetime | None:
    """시간대 없는 한국시간 값을 KST 시간대가 붙은 datetime으로 바꾼다."""
    if value is None:
        return None
    if isinstance(value, str):
        value = datetime.fromisoformat(value)
    return value.replace(tzinfo=KST)
