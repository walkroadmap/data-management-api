import io
from typing import Dict, List

import pyarrow as pa
import pyarrow.parquet as pq
import pytest

from common.config import config
from common.db.db import Database

from tests.conftest import FakeS3Storage


TABLE_NAME = "sample"
MANIFEST_S3_KEY = f"{config.S3_DATABASE_PATH}/{Database.MANIFEST_KEY}"


def _seed_committed_table(
        storage: FakeS3Storage, records: List[Dict], schema: pa.Schema, commit_id: str = "SEED"
) -> str:
    """commit()을 거치지 않고, 이미 커밋된 테이블이 있는 상태를 저장소에 직접 만든다."""
    buffer = io.BytesIO()
    pq.write_table(pa.Table.from_pylist(records, schema=schema), buffer)
    storage.put_bytes(Database._get_table_full_s3_key(TABLE_NAME, commit_id), buffer.getvalue())
    storage.put_dict(MANIFEST_S3_KEY, {"table_commit": {TABLE_NAME: {"commit_id": commit_id}}})
    return commit_id


def _read_rows(storage: FakeS3Storage, commit_id: str) -> List[Dict]:
    data = storage.get_object(Database._get_table_full_s3_key(TABLE_NAME, commit_id))
    return pq.read_table(io.BytesIO(data)).to_pylist()


def test_first_insert_uploads_new_file_without_committing(
        database: Database, fake_s3_storage: FakeS3Storage, sample_schema: pa.Schema
):
    """테이블이 없을 때 insert하면 새 커밋 파일에 레코드가 저장되고, manifest에는 기록되지 않는다."""
    commit_id = database.insert(TABLE_NAME, [{"id": "1", "name": "a"}], sample_schema)

    assert _read_rows(fake_s3_storage, commit_id) == [{"id": "1", "name": "a"}]
    manifest = fake_s3_storage.get_dict(MANIFEST_S3_KEY) or {}
    assert manifest.get("table_commit", {}).get(TABLE_NAME, {}).get("commit_id") != commit_id


def test_insert_appends_to_committed_table_as_new_file(
        database: Database, fake_s3_storage: FakeS3Storage, sample_schema: pa.Schema
):
    """커밋된 테이블이 있으면 기존 행 + 새 행을 새 커밋 파일로 저장하고, 기존 파일은 그대로 둔다."""
    seed_id = _seed_committed_table(fake_s3_storage, [{"id": "1", "name": "a"}], sample_schema)

    commit_id = database.insert(TABLE_NAME, [{"id": "2", "name": "b"}], sample_schema)

    assert commit_id != seed_id
    assert _read_rows(fake_s3_storage, commit_id) == [
        {"id": "1", "name": "a"},
        {"id": "2", "name": "b"},
    ]
    assert _read_rows(fake_s3_storage, seed_id) == [{"id": "1", "name": "a"}]


def test_insert_is_based_on_last_committed_data_only(
        database: Database, fake_s3_storage: FakeS3Storage, sample_schema: pa.Schema
):
    """커밋하지 않은 insert 결과는 다음 insert에 보이지 않는다."""
    _seed_committed_table(fake_s3_storage, [{"id": "1", "name": "a"}], sample_schema)

    database.insert(TABLE_NAME, [{"id": "2", "name": "b"}], sample_schema)  # 커밋하지 않음
    commit_id = database.insert(TABLE_NAME, [{"id": "3", "name": "c"}], sample_schema)

    assert _read_rows(fake_s3_storage, commit_id) == [
        {"id": "1", "name": "a"},
        {"id": "3", "name": "c"},
    ]


def test_insert_raises_and_uploads_nothing_when_validate_fails(
        database: Database, fake_s3_storage: FakeS3Storage, sample_schema: pa.Schema
):
    """validate에서 예외가 나면 그대로 전파되고 저장소에는 아무것도 쓰지 않는다."""
    _seed_committed_table(fake_s3_storage, [{"id": "1", "name": "a"}], sample_schema)
    objects_before = dict(fake_s3_storage.objects)

    def validate(record: Dict) -> None:
        if not record["name"]:
            raise ValueError("name is empty")

    with pytest.raises(ValueError, match="name is empty"):
        database.insert(
            TABLE_NAME,
            [{"id": "2", "name": "b"}, {"id": "3", "name": ""}],
            sample_schema,
            validate=validate,
        )

    assert fake_s3_storage.objects == objects_before


def test_insert_saves_transformed_records(
        database: Database, fake_s3_storage: FakeS3Storage, sample_schema: pa.Schema
):
    """transform이 있으면 변형된 레코드가 저장된다."""
    def transform(record: Dict) -> Dict:
        return {"id": record["id"], "name": record["name"].upper()}

    commit_id = database.insert(
        TABLE_NAME, [{"id": "1", "name": "a"}], sample_schema, transform=transform
    )

    assert _read_rows(fake_s3_storage, commit_id) == [{"id": "1", "name": "A"}]


def test_insert_raises_when_committed_file_is_missing(
        database: Database, fake_s3_storage: FakeS3Storage, sample_schema: pa.Schema
):
    """manifest에는 커밋이 있는데 해당 파일이 없으면 빈 테이블로 취급하지 않고 예외를 낸다."""
    fake_s3_storage.put_dict(MANIFEST_S3_KEY, {"table_commit": {TABLE_NAME: {"commit_id": "MISSING"}}})
    objects_before = dict(fake_s3_storage.objects)

    with pytest.raises(FileNotFoundError):
        database.insert(TABLE_NAME, [{"id": "1", "name": "a"}], sample_schema)

    assert fake_s3_storage.objects == objects_before
