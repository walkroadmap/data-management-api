from enum import StrEnum
import json
from typing import Any, Dict

import boto3
from botocore.exceptions import ClientError

from common.json import dump_json_defualt
from common.types import DefaultPydanticModel
from common import Logger


logger = Logger()


class SQSAction(StrEnum):
    CREATE_RESOURCE = "create"
    UPDATE_RESOURCE = "update"
    DELETE_RESOURCE = "delete"


class SQSResource(StrEnum):
    LOCATION = "location"


class SQSRequestModel(DefaultPydanticModel):
    action: SQSAction
    resource: SQSResource
    payload: DefaultPydanticModel
    correlation_id: str


class SQSManager: # FIFO QUEUE
    def __init__(self, sqs_url: str, message_group_id: str = "data-manager"):
        self.sqs_url = sqs_url
        self.sqs = boto3.client("sqs")
        self.message_group_id = message_group_id

    def send(self, message: SQSRequestModel) -> str | None:
        data_for_send =  message.payload.model_dump() | {"correlation_id": message.correlation_id }

        try:
            response = self.sqs.send_message(
                QueueUrl=self.sqs_url,
                MessageBody=json.dumps({
                    "action": message.action,
                    "resource": message.resource,
                    "data":data_for_send,
                }, default=dump_json_defualt),
                MessageGroupId=self.message_group_id,
                MessageAttributes={
                    "correlation_id": {"DataType": "String", "StringValue": message.correlation_id},
                },
                MessageDeduplicationId=self._generate_duplication_id(
                    message.correlation_id,
                    message.action,
                    message.resource,
                )
            )
        except ClientError as e:
            error_code = e.response["Error"]["Code"]
            error_message = e.response["Error"]["Message"]

            logger.error(
                "SQS에 Task 전송 실패",
                action=message.action,
                resource=message.resource,
                data=data_for_send,
                error_code=error_code,
                error_message=error_message,
            )

            self._log_sqs_result(
                message.action,
                message.resource,
                data=data_for_send,
                log_level="error",
                text="SQS Task 전송 실패",
                error_code=error_code,
                error_message=error_message,
            )

            return None

        logger.info(
            "SQS Task 전송 성공",
            action=message.action,
            resource=message.resource,

        )
        return response["MessageId"]


    @staticmethod
    def _generate_duplication_id(correlation_id: str, action: SQSAction, resource: SQSResource) -> str:
        """
        SQS 상의 Task 식별 아이디 -> 동일 Task 중복 실행 방지
        여기서는 요청식별자(correlation_id) + 액선 + 리소스 조합을 사용한다
        요청 식별 아이디가 있음에도 불구하고 "액션" "리소스"를 추가한 이유는,
        같은 식별 아이디에 다른 액선 또는 리소스에 대한 작업을 진행할 수 있기 때문이다.
        """
        return f"{correlation_id}-{action}-{resource}"


    @staticmethod
    def _log_sqs_result(
        action: SQSAction,
        resource: SQSResource,
        data: Dict[str, Any] | None = None,
        log_level: str = "info",
        text: str = "",
        **kwargs
    ):
        logging_func = {
            "info": logger.info,
            "warning": logger.warning,
            "error": logger.error,
        }.get(log_level)

        if not logging_func:
            raise TypeError("{} is not log level".format(log_level))

        logging_func(
            text,
            action=action,
            resource=resource,
            data=data,
            **kwargs,
        )
