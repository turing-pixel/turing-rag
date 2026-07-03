#!/usr/bin/env python3
"""Mirror local MinIO documents bucket to remote server."""

from __future__ import annotations

import io
import os
import sys
from pathlib import Path

from minio import Minio
from minio.error import S3Error

LOCAL_ENDPOINT = os.getenv("LOCAL_MINIO_ENDPOINT", "127.0.0.1:9010")
LOCAL_ACCESS_KEY = os.getenv("LOCAL_MINIO_ACCESS_KEY", "minioadmin")
LOCAL_SECRET_KEY = os.getenv("LOCAL_MINIO_SECRET_KEY", "minioadmin")

REMOTE_ENDPOINT = os.getenv("REMOTE_MINIO_ENDPOINT", "114.132.77.55:9000")
REMOTE_ACCESS_KEY = os.getenv("REMOTE_MINIO_ACCESS_KEY", "admin")
REMOTE_SECRET_KEY = os.getenv("REMOTE_MINIO_SECRET_KEY", "")
BUCKET = os.getenv("MINIO_BUCKET_NAME", "documents")


def load_production_secret() -> None:
    global REMOTE_SECRET_KEY
    if REMOTE_SECRET_KEY:
        return
    env_path = Path(__file__).resolve().parents[1] / ".env.production"
    if not env_path.exists():
        return
    for line in env_path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line.startswith("MINIO_SECRET_KEY="):
            REMOTE_SECRET_KEY = line.split("=", 1)[1].strip()
            break


def mirror_bucket(local: Minio, remote: Minio, bucket: str) -> tuple[int, int]:
    uploaded = 0
    skipped = 0
    for index, obj in enumerate(local.list_objects(bucket, recursive=True), start=1):
        object_name = obj.object_name
        if not object_name:
            continue
        try:
            remote.stat_object(bucket, object_name)
            skipped += 1
            if index % 200 == 0:
                print(f"[skip] {index} processed, uploaded={uploaded}, skipped={skipped}")
            continue
        except S3Error as error:
            if error.code not in {"NoSuchKey", "NoSuchObject", "NoSuchBucket"}:
                raise

        response = local.get_object(bucket, object_name)
        try:
            data = response.read()
            remote.put_object(
                bucket,
                object_name,
                io.BytesIO(data),
                length=len(data),
                content_type=response.headers.get("content-type"),
            )
            uploaded += 1
            if index % 50 == 0 or uploaded % 50 == 0:
                print(f"[upload] {object_name} ({len(data)} bytes) | total uploaded={uploaded}")
        finally:
            response.close()
            response.release_conn()

    return uploaded, skipped


def main() -> int:
    load_production_secret()
    if not REMOTE_SECRET_KEY:
        print("REMOTE_MINIO_SECRET_KEY is required", file=sys.stderr)
        return 1

    local = Minio(
        LOCAL_ENDPOINT,
        access_key=LOCAL_ACCESS_KEY,
        secret_key=LOCAL_SECRET_KEY,
        secure=False,
    )
    remote = Minio(
        REMOTE_ENDPOINT,
        access_key=REMOTE_ACCESS_KEY,
        secret_key=REMOTE_SECRET_KEY,
        secure=False,
    )

    if not local.bucket_exists(BUCKET):
        print(f"Local bucket missing: {BUCKET}", file=sys.stderr)
        return 1
    if not remote.bucket_exists(BUCKET):
        remote.make_bucket(BUCKET)

    uploaded, skipped = mirror_bucket(local, remote, BUCKET)
    print(f"Done. uploaded={uploaded}, skipped={skipped}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
