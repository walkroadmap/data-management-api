# build context는 반드시 리포지토리 루트여야 합니다.
# docker build -f lambdas/locations-images-upload-url/Dockerfile -t locations-images-upload-url .

FROM public.ecr.aws/lambda/python:3.14 AS builder

RUN pip install --no-cache-dir uv==0.12.1

WORKDIR /build

# 의존성 레이어를 소스 변경과 분리해 캐시 효율을 높인다.
COPY uv.lock pyproject.toml ./
COPY lambdas/locations-images-upload-url/pyproject.toml lambdas/locations-images-upload-url/pyproject.toml
COPY libs/common/pyproject.toml libs/common/pyproject.toml

RUN uv sync --package locations-images-upload-url --frozen --no-dev --no-install-workspace

COPY lambdas/locations-images-upload-url lambdas/locations-images-upload-url
COPY libs/common libs/common

RUN uv sync --package locations-images-upload-url --frozen --no-dev --no-editable

# 배포용 이미지는 별도로 생성 -> 빌드중에 생기는 데이터로 인해 용량이 커지는 것을 막기 위함
# 빌드용 이미지와 배포용 이미지 분리
FROM public.ecr.aws/lambda/python:3.14

COPY --from=builder /build/.venv/lib/python3.14/site-packages ${LAMBDA_TASK_ROOT}

CMD ["locations_images_upload_url.handler.handler"]
