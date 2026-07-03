#!/usr/bin/env sh
# Build slim API image and print size; smoke-test imports (no torch / unstructured).
set -e
cd "$(dirname "$0")/.."

IMAGE="${IMAGE:-turing-rag-backend-slim:test}"

echo "Building ${IMAGE} (INSTALL_HUGGINGFACE=false)..."
docker build -t "${IMAGE}" --build-arg INSTALL_HUGGINGFACE=false .

echo ""
docker images "${IMAGE}"

echo ""
echo "Smoke test: app imports, optional HF absent..."
docker run --rm "${IMAGE}" python -c "
from app.main import app
import importlib.util
assert importlib.util.find_spec('sentence_transformers') is None, 'torch stack should be omitted'
assert importlib.util.find_spec('unstructured') is None, 'unstructured should be omitted'
print('ok: slim image smoke test passed')
"
