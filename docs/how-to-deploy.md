# Lambda Container 배포 가이드

`libs/common`을 여러 Lambda가 공유하는 uv workspace 구조에서, Container Image 방식으로 AWS Lambda에 배포하는 방법을 정리한다.

## 전제 구조

- 루트 `pyproject.toml`이 uv workspace를 정의하고, `lambdas/*`와 `libs/common`이 workspace 멤버로 묶여 있다.
- 각 Lambda(`lambdas/locations` 등)는 `pyproject.toml`의 `dependencies`에 `common`을 선언하고, `[tool.uv.sources]`에서 `common = { workspace = true }`로 로컬 workspace 멤버임을 지정한다.
- 배포는 함수마다 별도 `Dockerfile`을 두고, 이미지를 빌드해 ECR에 올린 뒤 Lambda Container Image로 실행한다.
- 함수명은 `<이름>-dev` / `<이름>-prod`로 환경을 구분하고, 이미지는 리포지토리 하나(`locations`)에 태그(`dev` / `prod`)로 환경을 구분한다.

## Dockerfile 작성 요령

### 1. Build Context는 반드시 리포지토리 루트

`Dockerfile`은 `lambdas/locations/Dockerfile`처럼 함수 디렉토리 안에 두지만, `common`은 그보다 상위 경로(`libs/common`)에 있고 `uv.lock`도 루트에 있다. Docker는 Dockerfile 위치보다 상위 경로를 `COPY`할 수 없으므로, 빌드는 항상 루트에서 실행한다.

```
docker build -f lambdas/locations/Dockerfile -t locations:dev .
```

### 2. uv 설치는 pip으로

`ghcr.io/astral-sh/uv` 이미지에서 바이너리를 복사해오는 공식 패턴도 있지만, 사내망/프록시 환경에서 ghcr.io 인증 토큰 발급이 `403 Forbidden`으로 막히는 경우가 있다. AWS Lambda Python 베이스 이미지에는 `pip`이 기본 포함되어 있으므로, PyPI를 통해 설치하면 이 문제를 피할 수 있다.

```dockerfile
RUN pip install --no-cache-dir uv==0.12.1
```

### 3. 의존성 레이어와 소스 레이어 분리

Docker 레이어 캐시를 살리기 위해, `pyproject.toml` / `uv.lock`만 먼저 복사해 서드파티 의존성을 설치하고, 그 다음에 실제 소스 코드를 복사한다. 소스만 바뀌었을 때 서드파티 의존성 설치 레이어가 캐시로 재사용된다.

이때 주의할 점: `common`은 PyPI 패키지가 아니라 workspace 로컬 멤버라서, 소스 코드 없이는 빌드할 수 없다. 첫 번째 `uv sync`에서 `--no-install-project`를 쓰면 `locations` 자신만 제외될 뿐 그 의존성인 `common`은 여전히 빌드하려다 실패한다. 대신 workspace 멤버 전체를 건너뛰는 `--no-install-workspace`를 사용해야 한다.

```dockerfile
COPY uv.lock pyproject.toml ./
COPY lambdas/locations/pyproject.toml lambdas/locations/pyproject.toml
COPY libs/common/pyproject.toml libs/common/pyproject.toml

RUN uv sync --package locations --frozen --no-dev --no-install-workspace

COPY lambdas/locations lambdas/locations
COPY libs/common libs/common

RUN uv sync --package locations --frozen --no-dev --no-editable
```

### 4. `.dockerignore`에서 README.md를 제외하지 말 것

각 `pyproject.toml`에 `readme = "README.md"`가 선언되어 있으면, uv의 빌드 백엔드(`uv_build`)가 패키지를 빌드할 때 그 파일을 실제로 읽는다. `.dockerignore`에서 `README.md`를 제외하면 "파일이 없다"는 빌드 에러가 난다. `.git`, `.venv`, `__pycache__`, `.pytest_cache` 정도만 제외한다.

### 5. `--no-editable`로 실제 파일 설치

`uv sync`는 기본적으로 workspace 멤버(`locations`, `common`)를 editable 설치(소스 경로를 가리키는 링크)로 설치한다. 최종 이미지에는 `site-packages`만 복사하고 원본 소스 디렉토리는 포함하지 않으므로, editable 링크가 가리키는 경로가 존재하지 않아 `Unable to import module 'locations.handler': No module named 'locations'` 에러가 발생한다. `--no-editable`을 붙여 실제 파일로 복사되도록 강제한다.

### 6. 최종 스테이지는 `site-packages`만 복사

builder stage에서 만든 가상환경 중 `site-packages`만 `LAMBDA_TASK_ROOT`로 복사해 이미지를 가볍게 유지한다. Python 버전이 바뀌면 이 경로(`.venv/lib/python3.14/site-packages`)도 함께 수정해야 한다.

### 전체 예시 (`lambdas/locations/Dockerfile`)

```dockerfile
# build context는 반드시 리포지토리 루트여야 합니다.
# docker build -f lambdas/locations/Dockerfile -t locations .

FROM public.ecr.aws/lambda/python:3.14 AS builder

RUN pip install --no-cache-dir uv==0.12.1

WORKDIR /build

# 의존성 레이어를 소스 변경과 분리해 캐시 효율을 높인다.
COPY uv.lock pyproject.toml ./
COPY lambdas/locations/pyproject.toml lambdas/locations/pyproject.toml
COPY libs/common/pyproject.toml libs/common/pyproject.toml

RUN uv sync --package locations --frozen --no-dev --no-install-workspace

COPY lambdas/locations lambdas/locations
COPY libs/common libs/common

RUN uv sync --package locations --frozen --no-dev --no-editable

FROM public.ecr.aws/lambda/python:3.14

COPY --from=builder /build/.venv/lib/python3.14/site-packages ${LAMBDA_TASK_ROOT}

CMD ["locations.handler.handler"]
```

새 Lambda를 추가할 때는 이 구조를 그대로 복사해서 `--package` 값과 `CMD`의 모듈 경로만 바꾸면 된다.

## 최초 배포 절차

### 1. ECR 리포지토리 생성 (함수당 1회)

리포지토리는 환경별로 나누지 않고 하나(`locations`)로 두고, 태그로 `dev` / `prod`를 구분한다.

```
aws ecr create-repository --repository-name locations --region ap-northeast-2
```

### 2. ECR 로그인 (토큰 12시간 유효, 만료 시 재실행)

```
aws ecr get-login-password --region ap-northeast-2 \
  | docker login --username AWS --password-stdin <account-id>.dkr.ecr.ap-northeast-2.amazonaws.com
```

### 3. 이미지 빌드 & 태깅

```
docker build -f lambdas/locations/Dockerfile \
  -t <account-id>.dkr.ecr.ap-northeast-2.amazonaws.com/locations:dev .
```

### 4. 이미지 푸시

```
docker push <account-id>.dkr.ecr.ap-northeast-2.amazonaws.com/locations:dev
```

### 5. Lambda 실행 역할(Execution Role) 준비 (최초 1회)

`lambda.amazonaws.com`이 assume 가능한 IAM Role을 만들고 `AWSLambdaBasicExecutionRole`(CloudWatch Logs 쓰기) 정책을 부착한다. 이후 DB 등 다른 리소스 접근이 필요해지면 정책을 추가한다. 실수로 dev 코드가 prod 리소스에 접근하지 않도록 역할도 환경별로 분리하는 것을 권장한다.

### 6. Lambda 함수 생성

```
aws lambda create-function \
  --function-name locations-dev \
  --package-type Image \
  --code ImageUri=<account-id>.dkr.ecr.ap-northeast-2.amazonaws.com/locations:dev \
  --role <execution-role-arn> \
  --region ap-northeast-2
```

## 재배포 절차

### CLI

이미지를 다시 빌드하고 푸시한 뒤, 함수 코드만 갱신한다.

```
docker build -f lambdas/locations/Dockerfile \
  -t <account-id>.dkr.ecr.ap-northeast-2.amazonaws.com/locations:dev .
docker push <account-id>.dkr.ecr.ap-northeast-2.amazonaws.com/locations:dev
aws lambda update-function-code \
  --function-name locations-dev \
  --image-uri <account-id>.dkr.ecr.ap-northeast-2.amazonaws.com/locations:dev
```

`update-function-code`는 비동기로 처리되며, `LastUpdateStatus`가 `InProgress → Successful`로 바뀌는 데 몇십 초 걸릴 수 있다. (`aws lambda get-function --function-name locations-dev`로 확인)

### GUI (AWS 콘솔)

1. 리전을 **서울(ap-northeast-2)**로 맞춘다.
2. **Lambda** → 함수 목록에서 `locations-dev` 선택.
3. 함수 상세 화면 상단의 **"이미지 배포(Deploy new image)"** 클릭. (Container Image 타입 함수에서만 보인다.)
4. **"찾아보기(Browse images)"**로 리포지토리 `locations`, 태그 `dev` 선택 (또는 이미지 URI 직접 입력).
5. **"저장(Save)"** 클릭 → 상태가 **"업데이트 중" → "활성"**으로 바뀌면 반영 완료.
6. **Test** 탭에서 테스트 이벤트로 정상 동작 확인.

함수가 아직 없다면 **"함수 생성" → "컨테이너 이미지"**를 선택해 같은 방식으로 이미지를 지정하고 실행 역할을 선택(또는 새로 생성)해 생성한다.

## dev → prod 승격 (참고)

dev에서 검증이 끝난 이미지는 **재빌드하지 않고**, 같은 digest를 `prod` 태그로 재태깅해서 push하고 `locations-prod` 함수에 `update-function-code`로 반영한다. "빌드는 한 번, 승격은 재태깅"으로 가야 dev에서 테스트한 이미지와 prod에 올라가는 이미지가 완전히 동일함을 보장할 수 있다.

## 트러블슈팅 기록

| 증상 | 원인 | 해결 |
|---|---|---|
| `failed to fetch oauth token: unexpected status: 403 Forbidden` | ghcr.io 인증 토큰 발급이 사내망/프록시에서 막힘 | `ghcr.io/astral-sh/uv` 이미지 대신 `pip install uv`로 설치 |
| `Expected a Python module at: libs/common/src/common/__init__.py` | `--no-install-project`가 `common`(workspace 의존성)까지는 제외하지 않아, 소스 없이 빌드 시도 | `--no-install-workspace`로 workspace 멤버 전체를 건너뛰도록 변경 |
| `failed to open file .../README.md: No such file or directory` | `.dockerignore`가 `README.md`를 제외했는데, `pyproject.toml`의 `readme` 설정 때문에 빌드 시 필요 | `.dockerignore`에서 README 제외 규칙 삭제 |
| `Unable to import module 'locations.handler': No module named 'locations'` | `uv sync`가 workspace 멤버를 editable(링크) 설치해서, 소스 디렉토리를 복사하지 않은 최종 이미지에서 링크가 끊어짐 | `uv sync`에 `--no-editable` 추가 |
