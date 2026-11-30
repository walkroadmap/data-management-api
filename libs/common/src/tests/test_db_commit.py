import pyarrow as pa
import pytest

from common.config import config
from common.db.db import Database

from tests.conftest import FakeS3Storage


TABLE_NAME = "sample"
MANIFEST_S3_KEY = f"{config.S3_DATABASE_PATH}/{Database.MANIFEST_KEY}"


def test_commit_creates_manifest_when_not_exists(
        database: Database, fake_s3_storage: FakeS3Storage, sample_schema: pa.Schema
):
    """manifest가 없으면 새로 만들고, 테이블의 commit_id를 insert가 반환한 ID로 기록한다."""
    assert fake_s3_storage.get_dict(MANIFEST_S3_KEY) is None

    commit_id = database.insert(TABLE_NAME, [{"id": "1", "name": "a"}], sample_schema)
    database.commit([(TABLE_NAME, commit_id)])

    manifest = fake_s3_storage.get_dict(MANIFEST_S3_KEY)
    assert manifest["table_commit"][TABLE_NAME]["commit_id"] == commit_id
    assert manifest["table_commit"][TABLE_NAME]["created_at"]


def test_commit_updates_commit_id_of_existing_table(
        database: Database, fake_s3_storage: FakeS3Storage, sample_schema: pa.Schema
):
    """이미 커밋된 테이블을 다시 커밋하면 commit_id가 새 ID로 바뀐다."""
    first_id = database.insert(TABLE_NAME, [{"id": "1", "name": "a"}], sample_schema)
    database.commit([(TABLE_NAME, first_id)])

    second_id = database.insert(TABLE_NAME, [{"id": "2", "name": "b"}], sample_schema)
    database.commit([(TABLE_NAME, second_id)])

    manifest = fake_s3_storage.get_dict(MANIFEST_S3_KEY)
    assert second_id != first_id
    assert manifest["table_commit"][TABLE_NAME]["commit_id"] == second_id


def test_manifest_is_unchanged_without_commit(
        database: Database, fake_s3_storage: FakeS3Storage, sample_schema: pa.Schema
):
    """insert만 하고 commit하지 않으면 manifest는 insert 전과 똑같다."""
    first_id = database.insert(TABLE_NAME, [{"id": "1", "name": "a"}], sample_schema)
    database.commit([(TABLE_NAME, first_id)])
    manifest_before = fake_s3_storage.get_dict(MANIFEST_S3_KEY)

    database.insert(TABLE_NAME, [{"id": "2", "name": "b"}], sample_schema)  # 커밋하지 않음

    assert fake_s3_storage.get_dict(MANIFEST_S3_KEY) == manifest_before


def test_commit_keeps_other_tables_in_manifest(
        database: Database, fake_s3_storage: FakeS3Storage, sample_schema: pa.Schema
):
    """한 테이블만 커밋해도 manifest의 다른 테이블 항목은 그대로 남는다."""
    other_entry = {"commit_id": "OTHER", "created_at": "20261201 09:00:00.00"}
    fake_s3_storage.put_dict(MANIFEST_S3_KEY, {"table_commit": {"other": other_entry}})

    commit_id = database.insert(TABLE_NAME, [{"id": "1", "name": "a"}], sample_schema)
    database.commit([(TABLE_NAME, commit_id)])

    manifest = fake_s3_storage.get_dict(MANIFEST_S3_KEY)
    assert manifest["table_commit"]["other"] == other_entry
    assert manifest["table_commit"][TABLE_NAME]["commit_id"] == commit_id


def test_commit_records_multiple_tables_at_once(
        database: Database, fake_s3_storage: FakeS3Storage, sample_schema: pa.Schema
):
    """targets에 여러 테이블을 넣으면 한 번의 commit으로 모두 기록된다."""
    first_id = database.insert(TABLE_NAME, [{"id": "1", "name": "a"}], sample_schema)
    second_id = database.insert("sample_second", [{"id": "1", "name": "b"}], sample_schema)

    database.commit([(TABLE_NAME, first_id), ("sample_second", second_id)])

    manifest = fake_s3_storage.get_dict(MANIFEST_S3_KEY)
    assert manifest["table_commit"][TABLE_NAME]["commit_id"] == first_id
    assert manifest["table_commit"]["sample_second"]["commit_id"] == second_id


def test_commit_fails_without_any_change_when_commit_file_is_missing(
        database: Database, fake_s3_storage: FakeS3Storage, sample_schema: pa.Schema
):
    """targets 중 하나라도 커밋 파일이 없으면 예외를 내고, 정상 target도 포함해 manifest를 바꾸지 않는다."""
    first_id = database.insert(TABLE_NAME, [{"id": "1", "name": "a"}], sample_schema)
    database.commit([(TABLE_NAME, first_id)])
    manifest_before = fake_s3_storage.get_dict(MANIFEST_S3_KEY)

    valid_id = database.insert(TABLE_NAME, [{"id": "2", "name": "b"}], sample_schema)

    with pytest.raises(FileNotFoundError):
        database.commit([(TABLE_NAME, valid_id), ("sample_second", "MALICIOUS")])

    assert fake_s3_storage.get_dict(MANIFEST_S3_KEY) == manifest_before
