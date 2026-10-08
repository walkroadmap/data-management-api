from datetime import datetime
from typing import Any


def dump_json_defualt(o: Any) -> str:
    if isinstance(o, datetime):
        return o.strftime("%Y-%m-%d %H:%M:%S")
    raise TypeError(f"{type(o).__name__} is not JSON serializable")
