from enum import StrEnum
from typing import TYPE_CHECKING, Dict
import json

from common.config import config
from common.json_utils import dump_json_default

import boto3
from botocore.exceptions import ClientError

if TYPE_CHECKING:
    from mypy_boto3_s3.client import S3Client


class S3PresignedClientMethod(StrEnum):
    GET_OBJECT = "get_object"                   # 다운로드
    PUT_OBJECT = "put_object"                   # 업로드
    HEAD_OBJECT = "head_object"                 # 객체 메타데이터/존재 확인
    DELETE_OBJECT = "delete_object"             # 객체 삭제
    LIST_OBJECTS_V2 = "list_objects_v2"         # 버킷 내 객체 목록 조회
    GET_BUCKET_LOTATION = "get_bucket_location" # 버킷 리전 조회


class S3PresignedGenerator:
    s3: S3Client

    def __init__(self):
        self.s3 = boto3.client("s3")

    def get_presigned_url(
            self,
            bucket_name: str,
            key: str,
            method: S3PresignedClientMethod,
            expires_seconds: int,
    ) -> str:
        url = self.s3.generate_presigned_url(
            ClientMethod=method,
            Params={
                "Bucket": bucket_name,
                "Key": key,
            },
            ExpiresIn=expires_seconds,
        )

        return url


class S3Storage:
    s3: S3Client

    def __init__(self):
        self.s3 = boto3.client("s3", region_name=config.AWS_REGION_NAME)

    def put_object(self, key: str, body: str, content_type: str = "application/json") -> None:
        self.s3.put_object(
            Bucket=config.S3_BUCKET, Key=key, Body=body.encode("utf-8"), ContentType=content_type
        )

    def put_bytes(self, key: str, body: bytes) -> None:
        self.s3.put_object(Bucket=config.S3_BUCKET, Key=key, Body=body)

    def get_object(self, key: str) -> bytes | None:
        try:
            response = self.s3.get_object(Bucket=config.S3_BUCKET, Key=key)
        except self.s3.exceptions.NoSuchKey:
            return None

        return response["Body"].read()

    def get_dict(self, key: str) -> Dict | None:
        try:
            response = self.s3.get_object(Bucket=config.S3_BUCKET, Key=key)
        except self.s3.exceptions.NoSuchKey:
            return None

        return json.load(response["Body"])

    def put_dict(self, key: str, data: Dict) -> None:
        body = json.dumps(data, ensure_ascii=False, default=dump_json_default)
        self.put_object(key, body, content_type="application/json")

    def exists(self, key: str) -> bool:
        try:
            self.s3.head_object(Bucket=config.S3_BUCKET, Key=key)
        except ClientError as e:
            if e.response["Error"]["Code"] == "404":
                return False
            raise

        return True
