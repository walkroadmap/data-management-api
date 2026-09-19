from typing import Dict

from pydantic import BaseModel, Field


class BaseRestAPIRequestEvent(BaseModel):
    resource: str
    http_method: str = Field(alias="httpMethod")
    headers: Dict
    query_string_parameters: Dict = Field(alias="queryStringParameters")
    path_parameters: Dict = Field(alias="pathParameters")
    context: _RequestContext = Field(alias="requestContext")


class BaseHttpResponseEvent(BaseModel):
    status_code: int = Field(alias="statusCode")
    body: str


class _RequestContext(BaseModel):
    account_id: str = Field("accountId")
    api_id: str = Field("apiId")
    request_id: str = Field("requestId")
    stage: str # prod /dev / etc...
    body: str
    is_base64_encoded: bool = Field("isBase64Encoded")
