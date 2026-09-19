import uuid

from common import LambdaContext


class LambdaContextMock(LambdaContext):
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
