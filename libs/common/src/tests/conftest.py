import json
from typing import Dict

import pyarrow as pa
import pytest

from common.aws.s3 import S3Storage
from common.db.db import Database
from common.json_utils import dump_json_default


class FakeS3Storage(S3Storage):
    """실제 S3 대신 메모리(dict)에 저장하는 S3Storage.

    boto3 client를 만들지 않도록 부모 __init__은 호출하지 않는다.
    오버라이드하지 않은 메서드를 쓰면 self.s3가 없어 AttributeError가 나므로 실제 S3로 요청이 나갈 일은 없다.
    """

    objects: Dict[str, bytes]

    def __init__(self):
        self.objects = {}

    def put_object(self, key: str, body: str, content_type: str = "application/json") -> None:
        self.objects[key] = body.encode("utf-8")

    def put_bytes(self, key: str, body: bytes) -> None:
        self.objects[key] = body

    def get_object(self, key: str) -> bytes | None:
        return self.objects.get(key)

    def get_dict(self, key: str) -> Dict | None:
        data = self.objects.get(key)
        if data is None:
            return None
        return json.loads(data)

    def put_dict(self, key: str, data: Dict) -> None:
        body = json.dumps(data, ensure_ascii=False, default=dump_json_default)
        self.put_object(key, body)

    def exists(self, key: str) -> bool:
        return key in self.objects


@pytest.fixture
def fake_s3_storage() -> FakeS3Storage:
    return FakeS3Storage()


@pytest.fixture
def database(fake_s3_storage: FakeS3Storage) -> Database:
    return Database(fake_s3_storage)


@pytest.fixture
def sample_schema() -> pa.Schema:
    """테스트용 최소 스키마. 실제 테이블 스키마 변경에 영향받지 않도록 별도로 둔다."""
    return pa.schema([
        pa.field("id", pa.string()),
        pa.field("name", pa.string()),
    ])
