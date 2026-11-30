import io
from typing import Callable, Dict, List, Tuple
from uuid import uuid4
from datetime import datetime

from common.config import config
from common.aws.s3 import S3Storage

from common.time_utils import KST
import pyarrow as pa
import pyarrow.parquet as pq


type RecordValidator = Callable[[Dict], None]     # 삽입/수정 대상 데이터 validation -> 실패시 Exception 호출
type RecordTransfomer = Callable[[Dict], Dict]    # DB에 저장하기 위해 raw 된 데이터를 DB 컬럼에 맞게 변형


class Database:
    s3_storage: S3Storage
    MANIFEST_KEY: str = "manifest.json"

    def __init__(self, s3_storage: S3Storage):
        self.s3_storage = s3_storage

    def insert(
            self,
            table_name: str,
            records: List[Dict],
            schema: pa.Schema,
            validate: RecordValidator | None = None,
            transform: RecordTransfomer | None = None,
        ) -> str:
        records = self._preprocess_records(records, validate, transform)
        table = self._load_table(table_name, schema)
        new_row = pa.Table.from_pylist(records, schema=schema)
        table = pa.concat_tables([table, new_row])

        # S3 업로드
        return self._upload_table_to_s3(table_name, table)


    def select(self):
        pass


    def update(self):
        pass


    def delete(self):
        pass


    def commit(self, targets: List[Tuple[str, str]]):
        """실제 데이터 저장을 완전히 완료 처리하는 커밋 작업

        Args:
            targets (List[Tuple[str, str]]): [[테이블이름, 새 커밋 ID], ...]
        """
        s3_key = f"{config.S3_DATABASE_PATH}/{self.MANIFEST_KEY}"

        # 커밋 대상 파일 존재 여부 검사 - 하나라도 없으면 manifest를 수정하지 않는다
        for table_name, commit_id in targets:
            if not self.s3_storage.exists(self._get_table_full_s3_key(table_name, commit_id)):
                raise FileNotFoundError(f"Commit: {commit_id} of table: {table_name} is not found in S3 Storage.")

        # 파일 생성
        manifest = self.s3_storage.get_dict(s3_key)

        if not manifest:
            # 파일이 아예 없는 경우 여기서 자체적으로 생성한다.
            manifest =  {
                "table_commit": {
                }
            }

        # manifest 데이터 갱신
        now = datetime.now(KST).strftime("%Y%m%d %H:%M:%S.%f")[:-4]
        for table_name, commit_id in targets:
            manifest["table_commit"][table_name] = {
                "commit_id": commit_id,
                "created_at": now 
            }

        self.s3_storage.put_dict(s3_key, manifest)


    def _upload_table_to_s3(self, table_name: str, table_data: pa.Table) -> str:
        """테이블 데이터를 실제 S3로 업로드
        커밋 처리 까지 하지는 않는다

        Args:
            table_name (str): 테이블 이름
            table_data (pa.Table): 테이블 데이터

        Returns:
            str: 업로드 시점의 커밋 ID
        """
        buffer = io.BytesIO()
        new_commit_id = self._generate_commit_id()
        s3_key = self._get_table_full_s3_key(table_name, new_commit_id)

        pq.write_table(table_data, buffer)
        self.s3_storage.put_bytes(s3_key, buffer.getvalue())

        return new_commit_id


    def _get_latest_commit_id(self, table_name: str) -> str | None:
        """대상 테이블에 대한 최신 커밋 아이디를 가져오는 함수

        Args:
            table_name (str): 테이블 이름

        Returns:
            str: 커밋 아이디
            None: 커밋 아이디가 없는 경우
        """
        manifest = self.s3_storage.get_dict(f"{config.S3_DATABASE_PATH}/{self.MANIFEST_KEY}")

        if not manifest:
            return None

        return manifest.get("table_commit", {}).get(table_name, {}).get("commit_id")


    @staticmethod
    def _preprocess_records(
            records: List[Dict],
            validate: RecordValidator | None = None,
            transform: RecordTransfomer | None = None
    ) -> List[Dict]:
        """데이터 Write하기 전 수행하는 작업
        입력 데이터를 검증(validate) 하거나, 데이터 삽입(및 수정)에 맞게 변형(tramsform)

        Args:
            records (List[Dict]): 작업 대상 데이터
            validate (RecordValidator | None, optional): 입력 데이터 검증 함수
            transform (RecordTransfomer | None, optional): 입력 데이터를 DB 포맷에 맞게 변형하는 함수

        Returns:
            List[Dict]: DB에 뱌로 Write할 수 있게 변형된 데이터
        """
        if validate is not None:
            for record in records:
                validate(record)
        if transform is not None:
            records = [transform(record) for record in records]
        return records


    def _load_table(self, table_name: str, schema: pa.Schema, ignore_not_found: bool = True) -> pa.Table:
        """S3에서 수정 대상 Parquet 파일을 읽는다.

        테이블이 한 번도 커밋되지 않았고 ignore_not_found=True이면, 지정된 스키마를 가진 빈 테이블을 반환한다.
        manifest에 커밋이 있는데 파일이 없으면 데이터 불일치이므로 ignore_not_found와 관계없이 예외를 발생시킨다.

        Args:
            table_name (str): 테이블이름
            schema (pa.Schema): 테이블 스키마
            ignore_not_found (bool, optional): 테이블 자체가 없을때 빈 테이블로 가져올 건지 (False 면 에러 호출)

        Raises:
            FileNotFoundError: ignore_not_found=False이고 커밋된 테이블이 없을 때,
                또는 manifest가 가리키는 커밋 파일이 S3에 없을 때 발생

        Returns:
            pa.Table: 테이블 전체
        """
        # 대상 테이블의 커밋 번호 불러오기
        commit_id = self._get_latest_commit_id(table_name)
        if not commit_id:
            # 커밋 아이디가 없음 - 파일 자체가 없음
            if not ignore_not_found:
                raise FileNotFoundError(f"Key: {table_name} is not found in S3 Storage.")
            return pa.Table.from_pylist([], schema=schema)

        # 테이블 데이터 가져오기
        s3_key = self._get_table_full_s3_key(table_name, commit_id)
        bytedata = self.s3_storage.get_object(s3_key)
        if bytedata is None:
            # manifest에는 커밋이 있는데 파일이 없음 - 빈 테이블로 취급하면 기존 데이터가 유실되므로 항상 예외
            raise FileNotFoundError(f"Commit: {commit_id} of table: {table_name} is not found in S3 Storage.")

        return pq.read_table(io.BytesIO(bytedata), schema=schema)

    
    @staticmethod
    def _generate_commit_id() -> str:
        return str(uuid4()).replace("-", "").upper()


    @staticmethod
    def _get_table_full_s3_key(table_name: str, commit_id: str) -> str:
        return f"{config.S3_DATABASE_PATH}/{table_name}-cc{commit_id}.parquet"
