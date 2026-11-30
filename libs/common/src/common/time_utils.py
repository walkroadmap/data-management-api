from datetime import datetime, timedelta, timezone


KST = timezone(timedelta(hours=9), "KST")


def to_kst(value: datetime | str | None) -> datetime | None:
    """datetime을 KST 시간대가 붙은 datetime으로 바꾼다.

    - 시간대 없는 값: 한국시간으로 간주하고 KST 시간대만 붙인다.
    - 시간대 있는 값: UTC로 변환한 뒤 KST로 변환한다.
    """
    if value is None:
        return None
    if isinstance(value, str):
        value = datetime.fromisoformat(value)
    if value.tzinfo is None:
        return value.replace(tzinfo=KST)
    return value.astimezone(timezone.utc).astimezone(KST)
