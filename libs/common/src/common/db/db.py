import io
from typing import Callable, Dict, List
from uuid import uuid4

from common.aws.s3 import S3Storage

import pyarrow as pa
import pyarrow.parquet as pq


type RecordValidator = Callable[[Dict], None]     # 삽입/수정 대상 데이터 validation -> 실패시 Exception 호출
type RecordTransfomer = Callable[[Dict], Dict]    # DB에 저장하기 위해 raw 된 데이터를 DB 컬럼에 맞게 변형


class Database:
    s3_storage: S3Storage

    def __init__(self, s3_storage: S3Storage):
        self.s3_storage = s3_storage

    def insert(
            self,
            key: str,
            records: List[Dict],
            schema: pa.Schema,
            validate: RecordValidator | None = None,
            transform: RecordTransfomer | None = None,
        ):
        records = self._preprocess_records(records, validate, transform)
        table = self._load_table(key, schema)
        new_row = pa.Table.from_pylist(records, schema=schema)
        table = pa.concat_tables([table, new_row])

        # S3 업로드
        buffer = io.BytesIO()
        pq.write_table(table, buffer)
        self.s3_storage.put_bytes(key, buffer.getvalue())


    def select(self):
        pass


    def update(self):
        pass


    def delete(self):
        pass

    @staticmethod
    def _preprocess_records(
            records: List[Dict],
            validate: RecordValidator | None = None,
            transform: RecordTransfomer | None = None
        ) -> List[Dict]:
        if validate is not None:
            for record in records:
                validate(record)
        if transform is not None:
            records = [transform(record) for record in records]
        return records


    def _load_table(self, key: str, schema: pa.Schema, ignore_not_found: bool = True) -> pa.Table:
        """S3에서 수정 대상 Parquet 파일을 읽는다.

        파일이 없고 ignore_not_found=True이면, 지정된 스키마를 가진 빈 테이블을 반환한다.
        """
        bytedata = self.s3_storage.get_object(key)
        if bytedata is None:
            if ignore_not_found: # 비어있는 테이블로 생성
                return pa.Table.from_pylist([], schema=schema)
            raise FileNotFoundError(f"Key: {key} is not found in S3 Storage.")

        return pq.read_table(io.BytesIO(bytedata), schema=schema)
