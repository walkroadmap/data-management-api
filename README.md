# data-management-api
데이터 수집 및 관리 API (Serverless)



## 규칙

### 람다 함수 관련

람다 함수 이름 규칙은 아래와 같다
* walkroadmap-managementapi-{폴더명}-{dev|prod}


## 테스트 방법

### Lambda CLI 실행

각 람다 패키지에는 `handler`를 로컬에서 직접 실행해볼 수 있는 CLI가 등록되어 있다. CLI 이름은 람다 프로젝트명과 같다. 해당 람다 디렉토리(예: `lambdas/locations`)에서 실행한다.

| 람다 | CLI |
|---|---|
| `lambdas/locations` | `uv run locations` |
| `lambdas/locations-images-upload-url` | `uv run locations-images-upload-url` |
| `lambdas/worker` | `uv run worker` |

새 람다를 추가할 때도 `pyproject.toml`의 `[project.scripts]` 이름을 프로젝트명으로 짓는다. workspace의 모든 패키지가 `.venv` 하나를 공유하므로, 스크립트 이름이 겹치면 `.venv/Scripts/<이름>.exe`를 나중에 설치된 패키지가 덮어써서 다른 람다가 실행된다.

#### 요청 예시(`request-examples`)로 테스트하기 (권장)

각 람다 디렉토리의 `request-examples/`에는 실제 Lambda가 받는 event 전체 형태의 JSON 예시가 있다. API 람다는 API Gateway HTTP API(v2) event, worker는 SQS event 형태다. CLI로 테스트할 때는 event를 직접 작성하지 말고 이 파일을 `--event-file`로 넘기는 것을 권장한다. event 구조를 손으로 맞출 필요가 없고, PowerShell의 큰따옴표 문제(아래 주의사항)도 생기지 않는다.

| 람다 | 예시 파일 | 내용 |
|---|---|---|
| `locations` | `request-examples/post.json` | `POST /locations` 위치 생성 요청 |
| `locations-images-upload-url` | `request-examples/post.json` | `POST /locations/images/upload-url` 업로드 URL 발급 요청 |
| `worker` | `request-examples/location-create.json` | 위치 생성 SQS 메시지 3건 (정상 2건, 검증 실패 1건) |

```bash
cd lambdas/locations-images-upload-url
uv run locations-images-upload-url --event-file request-examples/post.json
```

- `locations`는 실제 SQS로 메시지를 보내고, `worker`는 실제 S3에 데이터를 쓴다. 실행 전에 `.env`가 dev 환경을 가리키는지 확인한다.
- 다른 케이스(검증 실패, 다른 HTTP 메서드 등)가 필요하면 기존 파일을 복사해 `request-examples/`에 추가한다. 파일 이름은 `post.json`, `post-invalid-body.json`처럼 메서드와 케이스를 드러내게 짓는다.
- 예시 파일은 저장소에 커밋되므로 실제 Access 토큰(`authorization` 헤더), 계정 ID, API ID, IP, presigned URL 서명 값을 넣지 않는다. CloudWatch에서 복사한 실제 event를 쓸 때는 이 값들을 지우거나 예시 값으로 바꾼다.

#### event를 넘기는 방법

```bash
cd lambdas/locations

# 1. event를 JSON 문자열로 직접 전달
uv run locations --event '{"requestContext": {"http": {"method": "GET"}}}'

# 2. event를 JSON 파일로 전달
uv run locations --event-file request-examples/post.json

# 3. 표준입력(stdin)으로 전달
echo '{"requestContext": {"http": {"method": "GET"}}}' | uv run locations

# 인자 없이 실행하면 event = {} 로 호출된다
uv run locations
```

#### ⚠️ PowerShell 사용 시 주의사항

`uv run locations`가 실행하는 것은 실제로는 `.venv/Scripts/locations.exe` 네이티브 실행파일이다. PowerShell은 네이티브 실행파일에 인자를 넘길 때 자체적으로 커맨드라인 문자열을 재직렬화하는데, 이 과정에서 **인자 문자열 내부의 큰따옴표(`"`)가 삭제되어 전달되는 문제**가 있다 (bash 등 POSIX 셸에서는 발생하지 않음).

```powershell
# 아래처럼 실행하면 큰따옴표가 사라진 채 전달되어 JSONDecodeError 발생
uv run locations --event '{"requestContext": {"http": {"method": "GET"}}}'
```

PowerShell에서는 다음 중 한 가지 방법을 사용한다.

```powershell
# 1. 내부 큰따옴표를 백슬래시로 이스케이프
uv run locations --event '{\"requestContext\": {\"http\": {\"method\": \"GET\"}}}'

# 2. event 파일 사용 (권장, 인자 이스케이프 문제 자체를 회피)
uv run locations --event-file request-examples/post.json

# 3. stdin으로 파이프 (인자가 아닌 표준입력으로 전달되므로 문제 없음)
Get-Content request-examples/post.json | uv run locations
```
