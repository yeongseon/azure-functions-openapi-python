# Azure Functions OpenAPI

> **翻译说明** — 本文档是英文 [README.md](README.md) 的译文，可能不是最新版本。请以英文原文为准。

> 已验证的首次运行请参阅[英文 Quickstart](README.md#quick-start)（PyPI 0.32.1、Python 3.11、Core Tools 4.8.0）。本库为 Python 3.11–3.14 的 v2 模型生成文档，不是 FastAPI 兼容层，也不执行运行时认证或请求验证。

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

其他语言: [English](README.md) | [한국어](README.ko.md) | [日本語](README.ja.md)

> ℹ️ 本翻译由社区维护，仅供参考，可能落后于最新的 [English README](README.md)。请以英文版为准。

为 **Azure Functions Python v2 编程模型**提供 OpenAPI（Swagger）文档生成和 Swagger UI。

## Why Use It

记录 Azure Functions HTTP API 通常需要手动维护单独的 OpenAPI 规范。`azure-functions-openapi` 可从带装饰器的处理函数自动生成规范，使文档和代码始终保持同步。

## Before / After

**❌ 不使用 azure-functions-openapi** — 手动维护规范

```python
# openapi_spec.json — 手写并手动更新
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


# function_app.py — 与上方的规范没有任何关联
@app.route(route="users", methods=["POST"])
def create_user(req): ...
```

规范会偏离，使用者只能猜测，也没有 Swagger UI。

**✅ 使用 azure-functions-openapi** — 规范就在处理器旁边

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


# 自动生成的端点：
# GET /api/openapi.json  — 始终与代码同步
# GET /api/docs          — 内置 Swagger UI
```

规范始终与代码一致，开箱即用的 Swagger UI。

## Scope

- Azure Functions Python **v2 编程模型**
- 基于 decorator 的 `func.FunctionApp()` 应用
- 使用 `@openapi` 记录文档的 HTTP 触发函数
- Pydantic schema 生成（需要 Pydantic v2）

此包**不支持**传统的基于 `function.json` 的 v1 编程模型。

## Features

- 用于 operation 元数据的 `@openapi` decorator
- `/openapi.json`、`/openapi.yaml` 和 `/docs` 端点
- 支持 query、path、header、body 和 response schema
- 带有安全默认值的 Swagger UI helper
- 用于生成和校验工作流的 CLI 工具

## CLI Quick Start

从应用了装饰器的函数应用生成 OpenAPI 规范：

```bash
# 安装
pip install azure-functions-openapi

# 从函数应用模块生成规范（注册 @openapi 路由）
azure-functions-openapi generate --app function_app --title "My API" --format json

# 美化输出并写入文件
azure-functions-openapi generate --app function_app --title "My API" --pretty --output openapi.json

# YAML 输出
azure-functions-openapi generate --app function_app --format yaml --output openapi.yaml
```

传入 `module:variable` 会解析 `FunctionApp` 实例，并同时发现由 `@validate_http` 或 `azure-functions-langgraph` 等生产者注册的端点元数据路由，将它们与你的 `@openapi` 路由合并为单一规范。仅传入 `module` 时，CLI 会导入模块（触发 `@openapi` 装饰器）生成规范，但不会扫描端点元数据。

```bash
azure-functions-openapi generate --app function_app:app --title "My API"
```

有关所有选项和 CI 集成示例，请参阅 [CLI 指南](docs/cli.md)。

## Installation

```bash
pip install azure-functions-openapi
```

你的 Function App 依赖应包含：

```text
azure-functions
azure-functions-openapi
```

## SDK Compatibility

本包通过单一隔离适配器（`azure_functions_openapi.adapters`）从 `azure-functions` SDK 发现路由、方法和处理器。发现采用 **公共 API 优先** 策略：通过公共、幂等的 `FunctionBuilder.build()` 枚举，其余内容均通过公共 `Function` 访问器（`get_function_name` / `get_user_function` / `get_bindings` / `is_http_function`）读取。适配器绝不调用非幂等的 `FunctionApp.get_functions()`。枚举时没有公共替代方案的 **唯一** 非公开令牌 `app._function_builders` 仅驻留在适配器内部，并由强制守卫测试覆盖。我们在 CI 中使用明确的矩阵进行验证。背景请参阅 [问题 #258](https://github.com/yeongseon/azure-functions-openapi-python/issues/258) 和 [问题 #327](https://github.com/yeongseon/azure-functions-openapi-python/issues/327)。

| `azure-functions` | Python 3.11 | Python 3.12 | Python 3.13 | Python 3.14 |
| ----------------- | :---------: | :---------: | :---------: | :---------: |
| `1.21.0`（下限）  | ✅ 已测试 |             |             |             |
| `1.24.0`          | ✅ 已测试 |             |             |             |
| `latest 1.x`      | ✅ 已测试 | ✅ 已测试 |           |           |
| `2.x` (`>=2,<3`)  |           |           | ✅ 已测试 | ✅ 已测试 |

`pyproject.toml` 中的版本锁定与解释器相关：在 Python < 3.13 上为 `azure-functions>=1.21.0,<2.0.0`，在 Python 3.13+ 上为 `azure-functions>=1.21.0,<3.0.0`（挡住未认证的 `azure-functions` 3.x）。下限为 `1.21.0` 是因为更早的版本会从 `FunctionBuilder.__call__` 返回 `None`（会破坏测试和 CLI 提取中对装饰处理器的直接调用）。之所以拆分，是因为 `azure-functions` 2.x 放弃了对 Python < 3.13 的支持，因此 2.x 系列仅在 Python 3.13+ 上可安装和提供。2.x 路径已通过 CI 中专用的基于 wheel 的兼容性矩阵（真实的 Python 3.13 和 3.14 解释器）以及真实 Azure 认证 —— 部署在 koreacentral Flex Consumption 计划上的 Python 3.13 Function App —— 得到验证。解除上限的相关工作请参阅 [问题 #528](https://github.com/yeongseon/azure-functions-openapi-python/issues/528) 和 [问题 #488](https://github.com/yeongseon/azure-functions-openapi-python/issues/488)。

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


# 使用普通的 Pydantic 模型描述你的 API。
class GreetRequest(BaseModel):
    name: str


class GreetResponse(BaseModel):
    message: str


# @openapi 会从下方的 @app.route 推断 route 和 method —
# 无需在此处重复指定。
@openapi(
    summary="Greet user",
    tags=["Example"],
    requests=GreetRequest,
    responses=GreetResponse,
)
@app.route(route="http_trigger", auth_level=func.AuthLevel.ANONYMOUS, methods=["POST"])
def http_trigger(req: func.HttpRequest) -> func.HttpResponse:
    # @openapi 仅记录请求/响应契约，并不进行验证。
    # 运行时验证请参阅 azure-functions-validation。
    data = req.get_json()
    name = data.get("name", "world")
    return func.HttpResponse(
        json.dumps({"message": f"Hello, {name}!"}),
        mimetype="application/json",
    )
```

> 当 `@openapi` 位于 `@app.route` 下方（最内层）时，它会在路由绑定存在之前执行。使用此顺序时，请通过包根目录的 `generate_openapi_spec(app=app)`、`get_openapi_json(app=app)`、`get_openapi_yaml(app=app)` 或 `generate_openapi_report(app=app)` 扫描应用以获得正确路径。省略 `app=` 时，无法验证的路由会发出非致命的 `unresolved-route` 警告并回退到函数名。由于该回退可能正是 Azure 的默认路由，因此即使 `strict=True` 也不会报错。

> **Pydantic v2 是必需依赖**，会随本包一起安装。`requests=` / `responses=` 接受 Pydantic 模型（推荐）**或**原始 JSON Schema dict（见下文）。

在完成的 app 上，用一次调用显式注册三个文档端点。

```python
register_openapi_routes(app, title="Sample API", version="1.0.0")
```

这个 opt-in 辅助函数只是在现有的 `FunctionApp` 上添加普通路由，不会在 import 时自动注册。如果主机的 `routePrefix` 不是 `/api`，请传入 `route_prefix=resolve_route_prefix(Path(__file__).with_name("host.json"))`（见[路由前缀指南](docs/route-prefix.md)）。

<details>
<summary>手动连接的替代方式: openapi.json / openapi.yaml / docs</summary>

```python
# 将生成的规范和 Swagger UI 作为普通 HTTP 路由提供。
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
<summary>高级：使用原始 JSON Schema 而非 Pydantic 描述模式</summary>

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

在本地可使用 Azure Functions Core Tools 运行。

```bash
func start
```

## Demo

代表性的 `webhook_receiver` 示例展示了采用该库后的完整效果：

- 你为 Azure Functions v2 的 HTTP 处理函数添加 `@openapi`。
- 该包会为该路由生成真实的 OpenAPI 文档。
- 同一路由会被渲染为 Swagger UI，便于在浏览器中查看。

### Generated Spec Result

生成的 OpenAPI 文件来自同一次示例运行，并被捕获为静态预览。因此，此 README 展示的就是代表性函数实际生成的文档。

![OpenAPI spec preview](docs/assets/webhook_receiver_openapi_spec_preview.png)

### Swagger UI Result

下面的网页预览也来自同一个代表性示例，并由该示例流程生成的 Swagger UI 页面自动渲染和截图得到。

![OpenAPI Swagger UI preview](docs/assets/webhook_receiver_openapi_swagger_ui_preview.png)

## Documentation

- 完整文档: [yeongseon.dev/azure-functions-python/openapi](https://yeongseon.dev/azure-functions-python/openapi/)
- 经过 smoke test 的示例: `examples/`
- [Installation Guide](docs/installation.md)
- [Usage Guide](docs/usage.md)
- [API Reference](docs/api.md)
- [CLI Guide](docs/cli.md)
- **扩展它：** [生产者指南 — 编写你自己的端点元数据](docs/extending/producer-guide.md)

## Ecosystem

本包是 **Azure Functions Python DX Toolkit** 的一部分。

**设计原则：** `azure-functions-openapi` 负责 API 文档与规范生成。`azure-functions-validation` 负责请求/响应校验与序列化。`azure-functions-langgraph` 负责 LangGraph 运行时暴露。

| 包 | 职责 |
|---------|------|
| **azure-functions-openapi-python** | OpenAPI 规范生成与 Swagger UI |
| [azure-functions-validation-python](https://github.com/yeongseon/azure-functions-validation-python) | 请求/响应校验与序列化 |
| [azure-functions-db-python](https://github.com/yeongseon/azure-functions-db-python) | 基于 SQLAlchemy 的数据库集成助手（基于轮询的伪触发器，输入/输出/客户端注入） |
| [azure-functions-langgraph-python](https://github.com/yeongseon/azure-functions-langgraph-python) | 面向 Azure Functions 的 LangGraph 部署适配器 |
| [azure-functions-scaffold-python](https://github.com/yeongseon/azure-functions-scaffold-python) | 项目脚手架 CLI |
| [azure-functions-logging-python](https://github.com/yeongseon/azure-functions-logging-python) | 结构化日志与可观测性 |
| [azure-functions-doctor-python](https://github.com/yeongseon/azure-functions-doctor-python) | 部署前诊断 CLI |
| [azure-functions-cookbook-python](https://github.com/yeongseon/azure-functions-cookbook-python) | 内部实践示例 — 可运行的完整工具链演示 |

## Disclaimer

本项目是独立的社区项目，与 Microsoft 没有关联，也未获得 Microsoft 的认可或维护。

Azure 和 Azure Functions 是 Microsoft Corporation 的商标。

## License

MIT
