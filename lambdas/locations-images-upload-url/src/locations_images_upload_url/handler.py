import uuid

from common.types import DefaultPydanticModel
from pydantic import Field

from common import (
    LambdaEventParser,
    LambdaContext,
    HttpAPIGatewayProxyEventModel,
    Logger,
    correlation_paths,
)
from common.aws.s3 import S3PresignedGenerator, S3PresignedClientMethod
from common.config import config
from common.http import RestAPIMethodForm, HttpMethod, response_serializer, restful


logger = Logger()


class _BodyModel(DefaultPydanticModel):
    file_extension: str = Field(alias="fileExtension") # 업로드할 파일의 확장자


class _ResponseModel(DefaultPydanticModel):
    s3_presigned_url: str = Field(alias="s3PresignedUrl")   # 업로드에 사용할 Presigned URL
    s3_file_key: str = Field(alias="s3FileKey") # 실제 S3상의 파일 위치
    expires_in: int = Field(alias="expiresIn") # Presigned URL 만료 까지의 시간


@response_serializer
def post(event: HttpAPIGatewayProxyEventModel, context: LambdaContext, body: _BodyModel):
    uploaded_filename = str(uuid.uuid4())

    generator = S3PresignedGenerator()
    key = f"{config.S3_ASSET_PATH}/location-images/{uploaded_filename}.{body.file_extension}"
    url = generator.get_presigned_url(
        config.S3_BUCKET,
        key,
        S3PresignedClientMethod.PUT_OBJECT,
        config.S3_PRESIGNED_URL_DEFAULT_EXPIRES_IN,
    )

    return _ResponseModel(
        s3_presigned_url=url,
        s3_file_key=key,
        expires_in=config.S3_PRESIGNED_URL_DEFAULT_EXPIRES_IN,
    ), 200


@logger.inject_lambda_context(correlation_id_path=correlation_paths.API_GATEWAY_HTTP)
@LambdaEventParser.event_parser(model=HttpAPIGatewayProxyEventModel)
@restful(method_map={
    HttpMethod.POST: RestAPIMethodForm(
        body=_BodyModel,
        handler=post,
    )
})
def handler(event: HttpAPIGatewayProxyEventModel, context: LambdaContext):
    pass
