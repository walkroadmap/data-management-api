from locations.handler import handler
from common.cli import run_by_cli


def main() -> None:
    run_by_cli(handler, "locations")
