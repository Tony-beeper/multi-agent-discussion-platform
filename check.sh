#!/bin/bash
set -euo pipefail

cd "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

python -m compileall -q .
echo "✅ Python syntax/indentation check passed."

