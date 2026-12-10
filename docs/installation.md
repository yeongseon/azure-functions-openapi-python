---
description: "Install azure-functions-openapi from PyPI, check the supported Python and Azure Functions SDK versions, and verify the installation."
---

# Installation

## Requirements

| Dependency | Version |
| --- | --- |
| Python | 3.11 -- 3.14 |
| Azure Functions Core Tools | Latest stable |
| Azure Functions programming model | v2 (`func.FunctionApp` with decorators) |

This library is **not** compatible with the legacy `function.json`-based v1 model.

### Python 3.15 boundary

The declared and supported installation range remains `>=3.11,<3.15`.
Classifiers advertise only Python 3.11 through 3.14. Python 3.15 is **not a
supported installation or Azure deployment target** for this package.

An isolated Linux x86-64 CPython 3.15.0 wheel probe on 2026-11-29 found:

| Check | Result |
| --- | --- |
| Normal candidate wheel install, without dependencies | Rejected by this package's `Requires-Python` upper bound |
| Runtime dependencies, with their own Python requirements enforced | Installed: azure-functions 2.4.0, Pydantic 2.14.4, pydantic-core 2.50.5, PyYAML 6.0.4 |
| Root import and installed CLI help/JSON generation | Passed after bypassing only this package's Python requirement |
| SDK-free registry JSON/YAML generation | Passed |
| FunctionApp discovery and Pydantic response schema generation | Passed |

The successful runtime checks are experimental evidence, not supported
installation evidence. No interpreter or dependency blocker was observed in
these narrow checks beyond this package's declared upper bound. They do not
verify the full suite, minimum dependency versions, other operating systems,
free-threaded Python, source installs, Core Tools, or a deployed Azure host.
The dependency bounds stay unchanged: `azure-functions>=1.21.0,<2.0.0` below
Python 3.13, `azure-functions>=1.21.0,<3.0.0` on Python 3.13+, and
`pydantic>=2.11.0,<3.0`. Passing latest dependencies does not certify the floors
on Python 3.15 or justify raising them for existing users.

CI keeps the full supported Python 3.11--3.14 matrix and adds a separate
Python 3.15 installation-boundary/runtime-probe job. This job must first observe
normal wheel rejection, then installs dependencies normally and bypasses the
Python requirement **only for the candidate wheel**, in a disposable venv.
It tests outside the checkout and reports the resolved versions. Reproduce it
from the repository root with an installed Python 3.15 interpreter:

```bash
make python315-probe PYTHON=python3.15
```

Do not use that experimental bypass for production installation. Broadening
support requires additional compatibility evidence; any future Azure deployment
claim needs separate real-host evidence at the claimed Python version. The
existing Python 3.13 Azure certification does not establish Python 3.15 host
support.

## Install from PyPI

```bash
pip install azure-functions-openapi
```

### Verify the installation

```bash
python -c "import azure_functions_openapi; print(azure_functions_openapi.__version__)"
```

### Optional dependencies

Install the `dev` extras for local development:

```bash
pip install azure-functions-openapi[dev]
```

Install the `docs` extras to build the documentation site locally:

```bash
pip install azure-functions-openapi[docs]
```

If you also use `azure-functions-validation` for request/response validation,
install it alongside — `scan_endpoint_metadata()` will auto-discover
validation metadata without any extra configuration:

```bash
pip install azure-functions-openapi azure-functions-validation
```


## Add to requirements.txt

Azure Functions reads `requirements.txt` during deployment. Ensure both the runtime
SDK and this library are listed:

```text
azure-functions
azure-functions-openapi
```

If your endpoints use Pydantic models for request or response schemas, add Pydantic
as well:

```text
pydantic>=2.11.0
```

## Dependency Floors

Declared runtime floors are `azure-functions>=1.21.0`, `pydantic>=2.11.0` and
`PyYAML>=5.1`. The `minimum-dependencies` CI job installs the exact floors on
Python 3.11 and runs the full test suite.

`PyYAML>=5.1` is a parser/API requirement: YAML output uses
`yaml.safe_dump(..., sort_keys=False)`, and `sort_keys` was added in PyYAML 5.1
(3.13 raises `TypeError`). It is separate from wheel availability: PyYAML
publishes CPython 3.11 wheels only from 6.0, so installing 5.1 on Python 3.11
builds from the source distribution. PyYAML 5.4.1 fails to build from source with
current Cython, but is not needed as a floor.

## Local Development Setup

Clone the repository and create a virtual environment:

```bash
git clone https://github.com/yeongseon/azure-functions-openapi-python.git
cd azure-functions-openapi-python
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -e .[dev]
```

Or use the Makefile shortcut:

```bash
make install
```

This creates the Hatch-managed environment and installs pre-commit hooks.

## Azure Functions Core Tools

The Core Tools provide the `func` CLI for local development and deployment.

Install using the official Microsoft instructions for your platform:

- **Windows**: [https://learn.microsoft.com/azure/azure-functions/functions-run-local](https://learn.microsoft.com/azure/azure-functions/functions-run-local)
- **macOS**: `brew tap azure/functions && brew install azure-functions-core-tools@4`
- **Linux**: [https://learn.microsoft.com/azure/azure-functions/functions-run-local](https://learn.microsoft.com/azure/azure-functions/functions-run-local)

Verify the installation:

```bash
func --version
```

## Deployment

### Azure Functions

Deploy with the Azure Functions Core Tools:

```bash
func azure functionapp publish <app-name>
```

The `requirements.txt` in your project root is installed automatically during deployment.

### Docker

If you deploy via a custom Docker image, install the package in your Dockerfile:

```dockerfile
FROM mcr.microsoft.com/azure-functions/python:4-python3.12

COPY requirements.txt /home/site/wwwroot/requirements.txt
RUN pip install -r /home/site/wwwroot/requirements.txt

COPY . /home/site/wwwroot
```

`4-python3.12` is just an example: `4` is the Functions runtime major version
and `python3.12` is the interpreter baked into the image. Swap it for whichever
supported interpreter your app targets. This package supports 3.11 through
3.14, and `mcr.microsoft.com/azure-functions/python` publishes `4-python3.11`,
`4-python3.12`, `4-python3.13`, and `4-python3.14`. Pick the tag that matches
the version you test against, and keep it in sync with your CI matrix.

## Upgrading

Upgrade to the latest release:

```bash
pip install --upgrade azure-functions-openapi
```

Check the [Changelog](changelog.md) for breaking changes before upgrading across
major or minor versions.
