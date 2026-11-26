from typing import Dict, Any

from common import (
    BatchProcessor,
    EventType,
    Logger,
    SQSRecord,
    process_partial_response,
)
from common.config import config


from common.aws.s3 import S3Storage
from common.db.db import Database
from worker.services.location import create_location
from worker.schemas.location import LocationCreateRequestModel


logger = Logger()
processor = BatchProcessor(event_type=EventType.SQS)

s3_storage = S3Storage()
db = Database(s3_storage)


HANDLER_MAP = {
    ("location", "create"): (LocationCreateRequestModel, create_location, [db]),
}


def record_handler(record: SQSRecord) -> None:
    _set_correlation_id(record)

    message = record.json_body
    action, resource = message.pop("action"), message.pop("resource")
    schema, func, args = HANDLER_MAP.get((resource, action), (None, None, []))

    if schema is None or func is None:
        raise ValueError(f"Wrong Command: resource-{resource}, action-{action}")

    data = schema.model_validate(message.get("data", {}))
    func(data, *args)


@logger.inject_lambda_context
def handler(event: Dict[str, Any], context: Any) -> Dict[str, Any]:
    return process_partial_response(
        event=event,
        record_handler=record_handler,
        processor=processor,
        context=context,
    )


def _set_correlation_id(record: SQSRecord):
    attr = record.message_attributes[config.SQS_KEY_CORRELATION_ID]
    if not (attr and attr.string_value):
        raise ValueError("Correlation ID does not exist")
    logger.set_correlation_id(attr.string_value)
