from enum import StrEnum
import os


class Stage(StrEnum):
    DEV = "dev"
    PROD = "prod"


_STAGE = Stage(os.getenv("STAGE", "dev"))


class Config:
    AWS_REGION_NAME: str = os.getenv("AWS_REGION_NAME")
    S3_BUCKET: str
    S3_DATABASE_PATH: str = "data"
    S3_ASSET_PATH: str = "asset"
    S3_PRESIGNED_URL_DEFAULT_EXPIRES_IN: int = 600  # S3 Presigned URL 제한시간 디폴트
    SQS_URL: str = os.getenv("SQS_URL")
    SQS_KEY_CORRELATION_ID = "correlation_id"


class DevConfig(Config):
    S3_BUCKET = "walkroadmap-develop"


class ProdConfig(Config):
    S3_BUCKET = "walkroadmap-prod"


config: Config = DevConfig() if _STAGE == Stage.DEV else ProdConfig()
