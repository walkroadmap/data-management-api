import argparse
import json
import sys
from typing import Callable

from common.types import LambdaContext, LambdaEvent, LambdaOutput


def run_by_cli(handler: Callable[[LambdaEvent, LambdaContext], LambdaOutput], handler_name: str):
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

    result = handler(event, None)
    print(json.dumps(result, ensure_ascii=False))
