from common.cli import run_by_cli
from worker.handler import handler


def main() -> None:
    run_by_cli(handler, "task")
