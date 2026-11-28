#!/usr/bin/env bash
set -euo pipefail

root=$PWD
python=${PYTHON:-python3.15}
"$python" -c 'import sys; assert sys.version_info[:2] == (3, 15); print(sys.version)'
tmp=$(mktemp -d "${TMPDIR:-/tmp}/openapi-python315.XXXXXXXX")
trap 'rm -rf "$tmp"' EXIT
: "${HATCH:?HATCH must name the Hatch executable}"
"$HATCH" build -t wheel "$tmp/dist"
"$python" -m venv "$tmp/venv"
candidate="$tmp/venv/bin/python"
wheel=("$tmp"/dist/*.whl)

# First prove the actual installation boundary, without dependency resolution.
if "$candidate" -m pip install --no-deps "${wheel[0]}" >"$tmp/rejection.log" 2>&1; then
    echo "Python 3.15 unexpectedly installed the candidate wheel" >&2
    exit 1
fi
cat "$tmp/rejection.log"
grep -F "requires a different Python" "$tmp/rejection.log"
grep -F "<3.15" "$tmp/rejection.log"

# Resolve dependencies with their own Requires-Python enforced. Only this
# package's metadata boundary is bypassed for the unsupported runtime probe.
"$candidate" - "${wheel[0]}" "$tmp/requirements.txt" <<'PY'
from email.parser import BytesParser
from pathlib import Path
import sys
from zipfile import ZipFile

with ZipFile(sys.argv[1]) as archive:
    name = next(name for name in archive.namelist() if name.endswith('.dist-info/METADATA'))
    metadata = BytesParser().parsebytes(archive.read(name))
Path(sys.argv[2]).write_text('\n'.join(metadata.get_all('Requires-Dist', [])))
PY
"$candidate" -m pip install -r "$tmp/requirements.txt" pytest
"$candidate" -m pip install --no-deps --ignore-requires-python "${wheel[0]}"
"$candidate" -m pip check
"$candidate" -m pip freeze
cp "$root/tests/test_installed_generation.py" "$tmp/test_installed_generation.py"
(cd "$tmp"; CHECKOUT="$root" "$candidate" -I - <<'PY'
import os
from pathlib import Path

import azure_functions_openapi

module = Path(azure_functions_openapi.__file__).resolve()
assert not module.is_relative_to(Path(os.environ['CHECKOUT']).resolve())
print(f'root import: {module}')
PY
"$tmp/venv/bin/azure-functions-openapi" --help
"$tmp/venv/bin/azure-functions-openapi" generate --title "Candidate API" --format json > cli.json
"$candidate" -I -c 'import json; from pathlib import Path; assert json.loads(Path("cli.json").read_text())["info"]["title"] == "Candidate API"'
"$candidate" -I -m pytest -q test_installed_generation.py)
