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

```bash
cd lambdas/locations

# 1. event를 JSON 문자열로 직접 전달
uv run locations --event '{"requestContext": {"http": {"method": "GET"}}}'

# 2. event를 JSON 파일로 전달
uv run locations --event-file event.json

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
uv run locations --event-file event.json

# 3. stdin으로 파이프 (인자가 아닌 표준입력으로 전달되므로 문제 없음)
Get-Content event.json | uv run locations
```
