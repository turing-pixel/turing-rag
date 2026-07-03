# syntax=docker/dockerfile:1
# Slim production image: core deps only by default (no torch/unstructured).
# Optional: docker build --build-arg INSTALL_HUGGINGFACE=true ...

FROM python:3.11-slim AS builder

WORKDIR /build

RUN sed -i 's|deb.debian.org|mirrors.cloud.tencent.com|g; s|security.debian.org|mirrors.cloud.tencent.com|g' \
    /etc/apt/sources.list.d/debian.sources 2>/dev/null || \
    sed -i 's|deb.debian.org|mirrors.cloud.tencent.com|g; s|security.debian.org|mirrors.cloud.tencent.com|g' \
    /etc/apt/sources.list 2>/dev/null || true

ENV PIP_INDEX_URL=https://mirrors.cloud.tencent.com/pypi/simple
ENV PIP_TRUSTED_HOST=mirrors.cloud.tencent.com

ARG INSTALL_HUGGINGFACE=false

RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    pkg-config \
    && rm -rf /var/lib/apt/lists/*

COPY requirements-core.txt requirements-extras-huggingface.txt ./

RUN pip install --no-cache-dir -r requirements-core.txt \
    && if [ "$INSTALL_HUGGINGFACE" = "true" ]; then \
         pip install --no-cache-dir -r requirements-extras-huggingface.txt; \
       fi

FROM python:3.11-slim AS runner

WORKDIR /app

RUN sed -i 's|deb.debian.org|mirrors.cloud.tencent.com|g; s|security.debian.org|mirrors.cloud.tencent.com|g' \
    /etc/apt/sources.list.d/debian.sources 2>/dev/null || \
    sed -i 's|deb.debian.org|mirrors.cloud.tencent.com|g; s|security.debian.org|mirrors.cloud.tencent.com|g' \
    /etc/apt/sources.list 2>/dev/null || true

RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    && rm -rf /var/lib/apt/lists/*

COPY --from=builder /usr/local/lib/python3.11/site-packages /usr/local/lib/python3.11/site-packages
COPY --from=builder /usr/local/bin /usr/local/bin

COPY . .

RUN mkdir -p uploads

ENV PYTHONPATH=/app
ENV ENVIRONMENT=production

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
