# Azure Functions OpenAPI

> **번역 안내** — 이 문서는 영어 [README.md](README.md)의 번역본이며, 최신 내용과 다를 수 있습니다. 정확한 내용은 영어 원문을 기준으로 확인해 주세요.

> 검증된 첫 실행: [영어 Quickstart](README.md#quick-start) (PyPI 0.32.1, Python 3.11, Core Tools 4.8.0). Python 3.11–3.14의 v2 모델용 문서 생성 라이브러리이며 FastAPI 호환 계층이나 런타임 인증/검증 기능이 아닙니다.

[![PyPI](https://img.shields.io/pypi/v/azure-functions-openapi.svg)](https://pypi.org/project/azure-functions-openapi/)
[![Downloads](https://static.pepy.tech/badge/azure-functions-openapi/month)](https://pepy.tech/project/azure-functions-openapi)
[![Python Version](https://img.shields.io/badge/python-3.11%20%7C%203.12%20%7C%203.13%20%7C%203.14-blue)](https://pypi.org/project/azure-functions-openapi/)
[![CI](https://github.com/yeongseon/azure-functions-openapi-python/actions/workflows/ci-test.yml/badge.svg)](https://github.com/yeongseon/azure-functions-openapi-python/actions/workflows/ci-test.yml)
[![Release](https://github.com/yeongseon/azure-functions-openapi-python/actions/workflows/publish.yml/badge.svg)](https://github.com/yeongseon/azure-functions-openapi-python/actions/workflows/publish.yml)
[![Security Scans](https://github.com/yeongseon/azure-functions-openapi-python/actions/workflows/security.yml/badge.svg)](https://github.com/yeongseon/azure-functions-openapi-python/actions/workflows/security.yml)
[![codecov](https://codecov.io/gh/yeongseon/azure-functions-openapi-python/branch/main/graph/badge.svg)](https://codecov.io/gh/yeongseon/azure-functions-openapi-python)
[![pre-commit](https://img.shields.io/badge/pre--commit-enabled-brightgreen?logo=pre-commit)](https://pre-commit.com/)
[![Docs](https://img.shields.io/badge/docs-yeongseon.dev-blue)](https://yeongseon.dev/azure-functions-python/openapi/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

다른 언어: [English](README.md) | [日本語](README.ja.md) | [简体中文](README.zh-CN.md)

> ℹ️ 이 번역은 커뮤니티가 관리하는 참고용 문서로, 최신 [English README](README.md)보다 뒤처질 수 있습니다. 정확한 최신 정보는 영어 원문을 기준으로 하세요.

**Azure Functions Python v2 프로그래밍 모델**을 위한 OpenAPI(Swagger) 문서화와 Swagger UI를 제공합니다.

## Why Use It

Azure Functions HTTP API를 문서화하려면 일반적으로 별도의 OpenAPI 스펙을 수동으로 유지해야 합니다. `azure-functions-openapi`는 데코레이터가 적용된 핸들러에서 자동으로 스펙을 생성하여 문서와 코드를 항상 동기화된 상태로 유지합니다.

## Before / After

**❌ azure-functions-openapi 없이** — 스펙을 손으로 관리

```python
# openapi_spec.json — 직접 작성하고 직접 갱신
{
    "paths": {
        "/api/users": {
            "post": {
                "summary": "Create user",
                "requestBody": {"...": "..."},
                "responses": {"200": {"...": "..."}},
            }
        }
    }
}


# function_app.py — 위 스펙과 아무런 연결이 없음
@app.route(route="users", methods=["POST"])
def create_user(req): ...
```

스펙은 어긋나고, 사용자는 추측하며, Swagger UI도 없습니다.

**✅ azure-functions-openapi 사용** — 스펙이 핸들러 옆에 존재

```python
from pydantic import BaseModel


class CreateUserRequest(BaseModel):
    name: str


class UserResponse(BaseModel):
    id: str
    name: str


@openapi(
    summary="Create user",
    requests=CreateUserRequest,
    responses=UserResponse,
)
@app.route(route="users", methods=["POST"])
def create_user(req): ...


# 자동 생성되는 엔드포인트:
# GET /api/openapi.json  — 항상 코드와 동기화
# GET /api/docs          — Swagger UI 포함
```

스펙이 항상 코드와 일치합니다. Swagger UI도 기본 제공됩니다.

## Scope

- Azure Functions Python **v2 프로그래밍 모델**
- decorator 기반 `func.FunctionApp()` 애플리케이션
- `@openapi`로 문서화된 HTTP 트리거 함수
- Pydantic 스키마 생성(Pydantic v2 필요)

이 패키지는 기존 `function.json` 기반의 v1 프로그래밍 모델은 지원하지 않습니다.

## Features

- operation 메타데이터를 위한 `@openapi` decorator
- `/openapi.json`, `/openapi.yaml`, `/docs` 엔드포인트
- query, path, header, body, response 스키마 지원
- 보안 기본값이 포함된 Swagger UI helper
- 생성 및 검증 워크플로를 위한 CLI 도구

## CLI Quick Start

데코레이터가 적용된 함수 앱에서 OpenAPI 스펙을 생성합니다.

```bash
# 설치
pip install azure-functions-openapi

# 함수 앱 모듈에서 스펙 생성 (@openapi 라우트 등록)
azure-functions-openapi generate --app function_app --title "My API" --format json

# 예쁘게 출력하여 파일로 저장
azure-functions-openapi generate --app function_app --title "My API" --pretty --output openapi.json

# YAML 출력
azure-functions-openapi generate --app function_app --format yaml --output openapi.yaml
```

`module:variable` 형식을 전달하면 `FunctionApp` 인스턴스를 확인하고, `@validate_http`나 `azure-functions-langgraph` 같은 프로듀서가 등록한 엔드포인트 메타데이터 라우트까지 함께 검색하여 `@openapi` 라우트와 하나의 스펙으로 병합합니다. `module`만 전달하면 CLI가 모듈을 임포트하여(`@openapi` 데코레이터 실행) 스펙을 생성하지만 엔드포인트 메타데이터는 검색하지 않습니다.

```bash
azure-functions-openapi generate --app function_app:app --title "My API"
```

모든 옵션과 CI 통합 예제는 [CLI 가이드](docs/cli.md)를 참고하세요.

## Installation

```bash
pip install azure-functions-openapi
```

Function App 의존성에는 다음이 포함되어야 합니다.

```text
azure-functions
azure-functions-openapi
```

## SDK Compatibility

이 패키지는 `azure-functions` SDK에서 라우트, 메서드, 핸들러를 하나의 격리된 어댑터(`azure_functions_openapi.adapters`)를 통해 검색합니다. 검색은 **공개 API 우선**으로, 공개적이고 멱등한 `FunctionBuilder.build()`로 열거하며 나머지는 모두 공개 `Function` 접근자(`get_function_name` / `get_user_function` / `get_bindings` / `is_http_function`)를 통해 읽습니다. 어댑터는 멱등하지 않은 `FunctionApp.get_functions()`를 절대 호출하지 않습니다. 열거에 공개 대체 수단이 없는 **유일한** 비공개 토큰 `app._function_builders`만 어댑터 내부에 격리되어 있으며 필수 가드 테스트로 보호됩니다. CI에서 명시적 매트릭스로 검증합니다. 배경은 [이슈 #258](https://github.com/yeongseon/azure-functions-openapi-python/issues/258)과 [이슈 #327](https://github.com/yeongseon/azure-functions-openapi-python/issues/327)을 참고하세요.

| `azure-functions` | Python 3.11 | Python 3.12 | Python 3.13 | Python 3.14 |
| ----------------- | :---------: | :---------: | :---------: | :---------: |
| `1.21.0` (최소)   | ✅ 테스트됨 |             |             |             |
| `1.24.0`          | ✅ 테스트됨 |             |             |             |
| `latest 1.x`      | ✅ 테스트됨 | ✅ 테스트됨 |             |             |
| `2.x` (`>=2,<3`)  |             |             | ✅ 테스트됨 | ✅ 테스트됨 |

`pyproject.toml`의 버전 핀은 인터프리터에 따라 다릅니다: Python < 3.13에서는 `azure-functions>=1.21.0,<2.0.0`, Python 3.13+에서는 `azure-functions>=1.21.0,<3.0.0`(미인증 `azure-functions` 3.x 차단)입니다. 최소 버전이 `1.21.0`인 이유는 그 이전 릴리스가 `FunctionBuilder.__call__`에서 `None`을 반환하기 때문입니다(테스트와 CLI 추출에서 데코레이트된 핸들러의 직접 호출이 깨짐). 이렇게 나눈 이유는 `azure-functions` 2.x가 Python < 3.13 지원을 중단하므로, 2.x 라인은 Python 3.13+에서만 설치 가능하고 제공되기 때문입니다. 2.x 경로는 CI의 전용 wheel 기반 호환성 매트릭스(실제 Python 3.13 및 3.14 인터프리터)와 실제 Azure 인증 — koreacentral의 Flex Consumption 요금제에 배포된 Python 3.13 Function App — 으로 검증되었습니다. 상한 해제 작업은 [이슈 #528](https://github.com/yeongseon/azure-functions-openapi-python/issues/528)과 [이슈 #488](https://github.com/yeongseon/azure-functions-openapi-python/issues/488)을 참고하세요.

## Quick Start

```python
import json

import azure.functions as func
from pydantic import BaseModel

from azure_functions_openapi import (
    get_openapi_json,
    get_openapi_yaml,
    openapi,
    register_openapi_routes,
    render_swagger_ui,
)

app = func.FunctionApp()


# 일반 Pydantic 모델로 API를 기술합니다.
class GreetRequest(BaseModel):
    name: str


class GreetResponse(BaseModel):
    message: str


# @openapi는 아래 @app.route에서 route와 method를 추론합니다 —
# 여기서 다시 지정할 필요가 없습니다.
@openapi(
    summary="Greet user",
    tags=["Example"],
    requests=GreetRequest,
    responses=GreetResponse,
)
@app.route(route="http_trigger", auth_level=func.AuthLevel.ANONYMOUS, methods=["POST"])
def http_trigger(req: func.HttpRequest) -> func.HttpResponse:
    # @openapi는 요청/응답 계약을 문서화할 뿐, 검증하지는 않습니다.
    # 런타임 검증은 azure-functions-validation을 참고하세요.
    data = req.get_json()
    name = data.get("name", "world")
    return func.HttpResponse(
        json.dumps({"message": f"Hello, {name}!"}),
        mimetype="application/json",
    )
```

> `@openapi`가 `@app.route` 아래(가장 안쪽)에 있으면 라우트 바인딩보다 먼저 실행됩니다. 이 순서를 사용할 때는 정확한 경로를 검색하도록 패키지 루트의 `generate_openapi_spec(app=app)`, `get_openapi_json(app=app)`, `get_openapi_yaml(app=app)` 또는 `generate_openapi_report(app=app)`를 사용하세요. `app=` 없이 생성하면 확인할 수 없는 경로에 대해 치명적이지 않은 `unresolved-route` 경고가 발생하고 함수 이름으로 대체됩니다. 이 대체 경로가 Azure의 올바른 기본 경로일 수 있으므로 `strict=True`에서도 오류가 발생하지 않습니다.

> **Pydantic v2는 필수 의존성**이며 이 패키지와 함께 설치됩니다. `requests=` / `responses=`는 Pydantic 모델(권장) **또는** 원시 JSON Schema dict(아래 참고)를 받습니다.

완성된 app에서 세 개의 문서 엔드포인트를 명시적으로 한 번에 등록합니다.

```python
register_openapi_routes(app, title="Sample API", version="1.0.0")
```

이 opt-in 헬퍼는 기존 `FunctionApp`에 일반 라우트를 추가할 뿐이며, import 시점에 자동으로 등록하지 않습니다. 호스트의 `routePrefix`가 `/api`가 아니면 `route_prefix=resolve_route_prefix(Path(__file__).with_name("host.json"))`를 전달하세요([라우트 접두사 가이드](docs/route-prefix.md)).

<details>
<summary>직접 연결하는 대안: openapi.json / openapi.yaml / docs</summary>

```python
# 생성된 스펙과 Swagger UI를 일반 HTTP 라우트로 제공합니다.
@app.route(route="openapi.json", auth_level=func.AuthLevel.ANONYMOUS, methods=["GET"])
def openapi_json(req: func.HttpRequest) -> func.HttpResponse:
    return func.HttpResponse(
        get_openapi_json(
            title="Sample API",
            description="OpenAPI document for the Sample API.",
            app=app,
        ),
        mimetype="application/json",
    )


@app.route(route="openapi.yaml", auth_level=func.AuthLevel.ANONYMOUS, methods=["GET"])
def openapi_yaml(req: func.HttpRequest) -> func.HttpResponse:
    return func.HttpResponse(
        get_openapi_yaml(
            title="Sample API",
            description="OpenAPI document for the Sample API.",
            app=app,
        ),
        mimetype="application/x-yaml",
    )


@app.route(route="docs", auth_level=func.AuthLevel.ANONYMOUS, methods=["GET"])
def swagger_ui(req: func.HttpRequest) -> func.HttpResponse:
    return render_swagger_ui()
```

</details>

<details>
<summary>고급: Pydantic 대신 원시 JSON Schema로 스키마 기술</summary>

```python
@openapi(
    summary="Greet user",
    tags=["Example"],
    requests={
        "type": "object",
        "properties": {"name": {"type": "string"}},
        "required": ["name"],
    },
    responses={
        200: {
            "description": "Successful greeting",
            "content": {
                "application/json": {
                    "schema": {
                        "type": "object",
                        "properties": {"message": {"type": "string"}},
                    }
                }
            },
        }
    },
)
@app.route(route="http_trigger", auth_level=func.AuthLevel.ANONYMOUS, methods=["POST"])
def http_trigger(req: func.HttpRequest) -> func.HttpResponse: ...
```

</details>

로컬에서는 Azure Functions Core Tools로 실행할 수 있습니다.

```bash
func start
```

## Demo

대표 `webhook_receiver` 예제는 이 라이브러리를 도입했을 때의 전체 결과를 보여줍니다.

- Azure Functions v2 HTTP 핸들러에 `@openapi`를 추가합니다.
- 패키지가 해당 라우트에 대한 실제 OpenAPI 문서를 생성합니다.
- 같은 라우트가 브라우저에서 확인할 수 있도록 Swagger UI로 렌더링됩니다.

### Generated Spec Result

생성된 OpenAPI 파일은 같은 예제 실행 결과에서 정적 미리보기로 캡처되었습니다. 따라서 이 README에는 대표 함수가 실제로 생성한 문서가 그대로 표시됩니다.

![OpenAPI spec preview](docs/assets/webhook_receiver_openapi_spec_preview.png)

### Swagger UI Result

아래 웹 미리보기 역시 같은 대표 예제에서 생성되었으며, 해당 예제 흐름이 만든 Swagger UI 페이지를 자동으로 렌더링해 캡처한 결과입니다.

![OpenAPI Swagger UI preview](docs/assets/webhook_receiver_openapi_swagger_ui_preview.png)

## Documentation

- 전체 문서: [yeongseon.dev/azure-functions-python/openapi](https://yeongseon.dev/azure-functions-python/openapi/)
- 스모크 테스트된 예제: `examples/`
- [Installation Guide](docs/installation.md)
- [Usage Guide](docs/usage.md)
- [API Reference](docs/api.md)
- [CLI Guide](docs/cli.md)
- **확장하기:** [프로듀서 가이드 — 자신만의 엔드포인트 메타데이터 작성](docs/extending/producer-guide.md)

## Ecosystem

이 패키지는 **Azure Functions Python DX Toolkit**의 일부입니다.

**설계 원칙:** `azure-functions-openapi`는 API 문서화와 스펙 생성을 담당합니다. `azure-functions-validation`은 요청/응답 검증과 직렬화를 담당합니다. `azure-functions-langgraph`는 LangGraph 런타임 노출을 담당합니다.

| 패키지 | 역할 |
|---------|------|
| **azure-functions-openapi-python** | OpenAPI 스펙 생성 및 Swagger UI |
| [azure-functions-validation-python](https://github.com/yeongseon/azure-functions-validation-python) | 요청/응답 검증 및 직렬화 |
| [azure-functions-db-python](https://github.com/yeongseon/azure-functions-db-python) | SQLAlchemy 기반 DB 통합 헬퍼 (폴링 기반 의사 트리거, 입력/출력/클라이언트 주입) |
| [azure-functions-langgraph-python](https://github.com/yeongseon/azure-functions-langgraph-python) | Azure Functions용 LangGraph 배포 어댑터 |
| [azure-functions-scaffold-python](https://github.com/yeongseon/azure-functions-scaffold-python) | 프로젝트 스캐폴딩 CLI |
| [azure-functions-logging-python](https://github.com/yeongseon/azure-functions-logging-python) | 구조화된 로깅 및 관측성 |
| [azure-functions-doctor-python](https://github.com/yeongseon/azure-functions-doctor-python) | 배포 전 진단 CLI |
| [azure-functions-cookbook-python](https://github.com/yeongseon/azure-functions-cookbook-python) | 도그푸드 예제 — 전체 툴킷을 활용하는 실행 가능한 레시피 |

## Disclaimer

이 프로젝트는 독립적인 커뮤니티 프로젝트이며 Microsoft와 제휴되어 있지 않고, Microsoft의 후원이나 유지보수를 받지 않습니다.

Azure 및 Azure Functions는 Microsoft Corporation의 상표입니다.

## License

MIT
