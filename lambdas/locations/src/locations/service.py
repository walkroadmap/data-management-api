from common.aws.sqs import SQSAction, SQSManager, SQSRequestModel, SQSResource
from locations.schemas import CreateLocationRequestBodyModel


def request_create_location_to_sqs(sqs: SQSManager, correlation_id: str, req: CreateLocationRequestBodyModel) -> str | None:
    sqs_request_model = SQSRequestModel(
        action=SQSAction.CREATE_RESOURCE,
        resource=SQSResource.LOCATION,
        correlation_id=correlation_id,
        payload=req,
    )

    return sqs.send(sqs_request_model)
