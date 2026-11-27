import argparse
import json
import sys
import uuid
from typing import Callable

from common import LambdaContext


class CliLambdaContext(LambdaContext):
    def __init__(self, function_name: str) -> None:
        self._function_name = function_name
        self._function_version = "$LATEST"
        self._invoked_function_arn = f"arn:aws:lambda:ap-northeast-2:000000000000:function:{function_name}"
        self._memory_limit_in_mb = 128
        self._aws_request_id = str(uuid.uuid4())
        self._log_group_name = f"/aws/lambda/{function_name}"
        self._log_stream_name = "local"
        self._identity = None  # type: ignore[assignment]
        self._client_context = None  # type: ignore[assignment]

    @staticmethod
    def get_remaining_time_in_millis() -> int:
        return 900_000


def run_by_cli(handler: Callable, handler_name: str):
    parser = argparse.ArgumentParser(description=f"{handler_name} 람다 handler를 로컬에서 실행")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--event", help="event로 사용할 JSON 문자열")
    group.add_argument("--event-file", help="event로 사용할 JSON 파일 경로")
    args = parser.parse_args()

    if args.event_file:
        with open(args.event_file, encoding="utf-8") as f:
            event = json.load(f)
    elif args.event:
        print(args.event)
        print(type(args.event))
        event = json.loads(args.event)
    elif not sys.stdin.isatty():
        event = json.load(sys.stdin)
    else:
        event = {}

    result = handler(event, CliLambdaContext(handler_name))
    try:
        print(json.dumps(result, ensure_ascii=False))
    except TypeError: # 실패 (4xx, 5xx)
        print(result)