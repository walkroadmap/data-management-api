from locations_images_upload_url.handler import handler
from common.cli import run_by_cli


def main() -> None:
    run_by_cli(handler, "locations/images/upload-url")
