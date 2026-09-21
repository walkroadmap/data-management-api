from enum import StrEnum

import boto3


class S3PresignedClientMethod(StrEnum):
    GET_OBJECT = "get_object"                   # 다운로드
    PUT_OBJECT = "put_object"                   # 업로드
    HEAD_OBJECT = "head_object"                 # 객체 메타데이터/존재 확인
    DELETE_OBJECT = "delete_object"             # 객체 삭제
    LIST_OBJECTS_V2 = "list_objects_v2"         # 버킷 내 객체 목록 조회
    GET_BUCKET_LOTATION = "get_bucket_location" # 버킷 리전 조회


class S3PresignedGenerator:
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
