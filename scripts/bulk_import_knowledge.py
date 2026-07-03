#!/usr/bin/env python3
"""
Bulk-import documents into system knowledge bases from a local directory tree.

Layout (strict one level under --root):
  import_root/
    KB名称/
      file.pdf
      pack.zip          # extracted in-place under this KB folder only (top-level zips)
      legacy.doc        # converted to .docx via LibreOffice before upload

Requires a superuser account (is_system KB create/write). Uses the same HTTP flow as the web UI.

Per knowledge base: Phase 1 uploads all files, then Phase 2 calls process in small jobs
(default one file per job) and waits for each job before the next (server processes sequentially).

Example (interactive — omit root/user/password to be prompted):
  python scripts/bulk_import_knowledge.py

Example (CLI):
  python scripts/bulk_import_knowledge.py \\
    --root ./data/kb-import \\
    --api-base http://localhost:8000 \\
    --username admin --password '***'

Environment (optional):
  BULK_IMPORT_API_BASE, BULK_IMPORT_USERNAME, BULK_IMPORT_PASSWORD
"""

from __future__ import annotations

import argparse
import getpass
import logging
import os
import shutil
import subprocess
import sys
import tempfile
import time
import zipfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Iterable, Optional

import httpx

logger = logging.getLogger(__name__)

UPLOADABLE_EXTENSIONS = {".pdf", ".docx", ".txt", ".md"}
MAX_UPLOAD_BYTES = 50 * 1024 * 1024
DEFAULT_UPLOAD_BATCH = 10
DEFAULT_PROCESS_WAVE_SIZE = 1
DEFAULT_HTTP_TIMEOUT_SECONDS = 600.0
DEFAULT_TASK_POLL_BATCH_SIZE = 80
DEFAULT_POLL_INTERVAL_SECONDS = 3.0
DEFAULT_TASK_TIMEOUT_SECONDS = 7200
DEFAULT_WAVE_DELAY_SECONDS = 0.5
DEFAULT_EMBED_RETRY_ROUNDS = 2

SKIP_DIR_NAMES = {"__MACOSX"}
SKIP_FILE_NAMES = {".DS_Store", "Thumbs.db"}


@dataclass
class ImportStats:
    knowledge_bases_total: int = 0
    knowledge_bases_ok: int = 0
    knowledge_bases_failed: int = 0
    files_uploaded: int = 0
    files_skipped_exists: int = 0
    files_failed: int = 0
    errors: list[str] = field(default_factory=list)


class BulkImportClient:
    def __init__(
        self,
        api_base: str,
        token: str,
        timeout: float = DEFAULT_HTTP_TIMEOUT_SECONDS,
    ) -> None:
        base = api_base.rstrip("/")
        self._client = httpx.Client(
            base_url=base,
            headers={"Authorization": f"Bearer {token}"},
            timeout=timeout,
        )

    def close(self) -> None:
        self._client.close()

    def list_knowledge_bases(self) -> list[dict[str, Any]]:
        response = self._client.get("/api/knowledge-base", params={"skip": 0, "limit": 1000})
        response.raise_for_status()
        data = response.json()
        if not isinstance(data, list):
            raise RuntimeError("Unexpected knowledge base list response")
        return data

    def delete_knowledge_base(self, kb_uuid: str) -> None:
        response = self._client.delete(f"/api/knowledge-base/{kb_uuid}")
        response.raise_for_status()

    def create_system_knowledge_base(self, name: str) -> dict[str, Any]:
        response = self._client.post(
            "/api/knowledge-base",
            json={"name": name, "is_system": True},
        )
        response.raise_for_status()
        return response.json()

    def upload_documents(
        self, kb_uuid: str, paths: list[Path]
    ) -> list[dict[str, Any]]:
        files = []
        try:
            for path in paths:
                files.append(
                    (
                        "files",
                        (path.name, path.open("rb"), _guess_content_type(path)),
                    )
                )
            response = self._client.post(
                f"/api/knowledge-base/{kb_uuid}/documents/upload",
                files=files,
            )
            response.raise_for_status()
            data = response.json()
            if not isinstance(data, list):
                raise RuntimeError("Unexpected upload response")
            return data
        finally:
            for _, (_, handle, _) in files:
                handle.close()

    def process_documents(
        self, kb_uuid: str, upload_results: list[dict[str, Any]]
    ) -> list[dict[str, Any]]:
        response = self._client.post(
            f"/api/knowledge-base/{kb_uuid}/documents/process",
            json=upload_results,
        )
        response.raise_for_status()
        payload = response.json()
        tasks = payload.get("tasks") if isinstance(payload, dict) else None
        if not isinstance(tasks, list):
            raise RuntimeError("Unexpected process response")
        return tasks

    def get_task_statuses(
        self, kb_uuid: str, task_ids: list[int]
    ) -> dict[str, dict[str, Any]]:
        if not task_ids:
            return {}
        merged: dict[str, dict[str, Any]] = {}
        for batch in _chunked_list(task_ids, DEFAULT_TASK_POLL_BATCH_SIZE):
            task_ids_param = ",".join(str(task_id) for task_id in batch)
            response = self._client.get(
                f"/api/knowledge-base/{kb_uuid}/documents/tasks",
                params={"task_ids": task_ids_param},
            )
            response.raise_for_status()
            data = response.json()
            if not isinstance(data, dict):
                raise RuntimeError("Unexpected tasks response")
            merged.update(data)
        return merged

    def retry_failed_documents(self, kb_uuid: str) -> dict[str, Any]:
        response = self._client.post(
            f"/api/knowledge-base/{kb_uuid}/documents/retry-failed",
        )
        response.raise_for_status()
        payload = response.json()
        if not isinstance(payload, dict):
            raise RuntimeError("Unexpected retry-failed response")
        return payload


def _guess_content_type(path: Path) -> str:
    extension = path.suffix.lower()
    mapping = {
        ".pdf": "application/pdf",
        ".docx": (
            "application/vnd.openxmlformats-officedocument"
            ".wordprocessingml.document"
        ),
        ".txt": "text/plain",
        ".md": "text/markdown",
    }
    return mapping.get(extension, "application/octet-stream")


def _normalize_api_base(api_base: str) -> str:
    return api_base.rstrip("/")


def check_api_reachable(api_base: str) -> None:
    """Fail fast with actionable message when API is down or proxied with 502."""
    base = _normalize_api_base(api_base)
    try:
        with httpx.Client(base_url=base, timeout=10.0) as client:
            response = client.get("/api/health")
    except httpx.ConnectError as exc:
        raise RuntimeError(
            f"无法连接 API ({base})。请先在项目根目录启动后端，例如：\n"
            "  pnpm dev\n"
            "或：pnpm dev:app\n"
            "确认 http://127.0.0.1:8000/api/health 返回 healthy 后再运行本脚本。"
        ) from exc
    except httpx.TimeoutException as exc:
        raise RuntimeError(
            f"连接 API 超时 ({base})，请确认 uvicorn 已启动且端口未被占用。"
        ) from exc

    if response.status_code >= 500:
        raise RuntimeError(
            f"API 返回 {response.status_code} ({base}/api/health)。"
            " 常见原因：8000 端口被其它代理占用而后端未启动。"
            " 请在本机执行 curl http://127.0.0.1:8000/api/health 检查；"
            " 若失败，在项目根目录运行 pnpm dev 后再导入。"
        )
    if response.status_code != 200:
        raise RuntimeError(
            f"API 健康检查异常: GET {base}/api/health -> HTTP {response.status_code}"
        )


def login(api_base: str, username: str, password: str) -> str:
    base = _normalize_api_base(api_base)
    with httpx.Client(base_url=base, timeout=60.0) as client:
        response = client.post(
            "/api/auth/token",
            data={"username": username, "password": password},
        )
        if response.status_code >= 500:
            raise RuntimeError(
                f"登录失败: HTTP {response.status_code} ({base}/api/auth/token)。"
                " 若 Web 能登录而脚本不能，请尝试 --api-base http://127.0.0.1:8000"
            )
        if response.status_code == 401:
            raise RuntimeError("用户名或密码错误（需超级管理员账号）。")
        response.raise_for_status()
        payload = response.json()
    token = payload.get("access_token")
    if not token:
        raise RuntimeError("Login succeeded but access_token is missing")
    return token


def find_libreoffice_command() -> str | None:
    for command in ("soffice", "libreoffice"):
        if shutil.which(command):
            return command
    return None


def convert_doc_files(kb_dir: Path, libreoffice_command: str) -> list[Path]:
    converted: list[Path] = []
    doc_files = sorted(kb_dir.glob("*.doc"))
    if not doc_files:
        return converted

    with tempfile.TemporaryDirectory(prefix="bulk_import_docx_") as temporary_directory:
        output_dir = Path(temporary_directory)
        for doc_path in doc_files:
            logger.info("Converting %s -> docx", doc_path.name)
            result = subprocess.run(
                [
                    libreoffice_command,
                    "--headless",
                    "--convert-to",
                    "docx",
                    "--outdir",
                    str(output_dir),
                    str(doc_path),
                ],
                capture_output=True,
                text=True,
                check=False,
            )
            if result.returncode != 0:
                stderr = (result.stderr or result.stdout or "").strip()
                raise RuntimeError(
                    f"LibreOffice failed for {doc_path.name}: {stderr or 'unknown error'}"
                )
            produced = output_dir / f"{doc_path.stem}.docx"
            if not produced.is_file():
                raise RuntimeError(f"Expected converted file missing: {produced.name}")
            target = kb_dir / produced.name
            shutil.move(str(produced), str(target))
            converted.append(target)
            logger.info("Wrote %s", target.name)
    return converted


def _safe_zip_extract(zip_path: Path, destination: Path) -> None:
    destination.mkdir(parents=True, exist_ok=True)
    resolved_destination = destination.resolve()
    with zipfile.ZipFile(zip_path) as archive:
        for member in archive.namelist():
            if member.endswith("/"):
                continue
            member_path = Path(member)
            if member_path.is_absolute() or ".." in member_path.parts:
                raise ValueError(f"Unsafe zip entry in {zip_path.name}: {member}")
            target = (destination / member_path).resolve()
            if not str(target).startswith(str(resolved_destination)):
                raise ValueError(f"Zip path traversal blocked in {zip_path.name}: {member}")
            target.parent.mkdir(parents=True, exist_ok=True)
            with archive.open(member) as source, target.open("wb") as sink:
                shutil.copyfileobj(source, sink)


def extract_top_level_zip_files(kb_dir: Path) -> list[Path]:
    extracted_roots: list[Path] = []
    for zip_path in sorted(kb_dir.glob("*.zip")):
        extract_dir = kb_dir / zip_path.stem
        if extract_dir.exists():
            shutil.rmtree(extract_dir)
        logger.info("Extracting %s -> %s/", zip_path.name, extract_dir.name)
        _safe_zip_extract(zip_path, extract_dir)
        extracted_roots.append(extract_dir)
    return extracted_roots


def _should_skip_path(path: Path) -> bool:
    for part in path.parts:
        if part in SKIP_DIR_NAMES or part.startswith("."):
            return True
    return path.name in SKIP_FILE_NAMES


def collect_uploadable_files(kb_dir: Path) -> list[Path]:
    files: list[Path] = []
    for path in sorted(kb_dir.rglob("*")):
        if not path.is_file():
            continue
        if _should_skip_path(path.relative_to(kb_dir)):
            continue
        extension = path.suffix.lower()
        if extension not in UPLOADABLE_EXTENSIONS:
            continue
        if path.stat().st_size > MAX_UPLOAD_BYTES:
            logger.warning("Skipping oversized file (>50MB): %s", path)
            continue
        if path.stat().st_size == 0:
            logger.warning("Skipping empty file: %s", path)
            continue
        files.append(path)
    return files


def _chunked(items: list[Path], size: int) -> Iterable[list[Path]]:
    for index in range(0, len(items), size):
        yield items[index : index + size]


def _chunked_list(items: list[int], size: int) -> Iterable[list[int]]:
    for index in range(0, len(items), size):
        yield items[index : index + size]


def _chunked_upload_results(
    items: list[dict[str, Any]], size: int
) -> Iterable[list[dict[str, Any]]]:
    batch_size = max(1, size)
    for index in range(0, len(items), batch_size):
        yield items[index : index + batch_size]


def wait_for_tasks(
    client: BulkImportClient,
    kb_uuid: str,
    task_ids: list[int],
    *,
    poll_interval_seconds: float,
    timeout_seconds: float,
) -> dict[int, dict[str, Any]]:
    deadline = time.monotonic() + timeout_seconds
    pending = set(task_ids)
    last_status: dict[int, dict[str, Any]] = {}
    completed_count = 0

    while pending and time.monotonic() < deadline:
        raw = client.get_task_statuses(kb_uuid, list(pending))
        for key, value in raw.items():
            task_id = int(key)
            last_status[task_id] = value
            status = value.get("status")
            file_name = value.get("file_name") or task_id
            progress = value.get("progress")
            message = value.get("progress_message")
            if status in ("completed", "failed"):
                pending.discard(task_id)
                if status == "failed":
                    error_message = value.get("error_message") or "unknown error"
                    logger.error("Task %s failed (%s): %s", task_id, file_name, error_message)
                else:
                    completed_count += 1
                    if completed_count == 1 or completed_count % 25 == 0:
                        logger.info(
                            "Progress: %d/%d task(s) completed",
                            completed_count,
                            len(task_ids),
                        )
            else:
                logger.debug(
                    "Task %s %s (%s%%) %s",
                    task_id,
                    status,
                    progress,
                    message,
                )
        if pending:
            time.sleep(poll_interval_seconds)

    if pending:
        raise TimeoutError(
            f"Timed out after {timeout_seconds}s waiting for tasks: {sorted(pending)}"
        )
    return last_status


def ensure_system_knowledge_base(
    client: BulkImportClient,
    name: str,
    *,
    dry_run: bool,
    append: bool,
) -> str | None:
    matches = [
        kb
        for kb in client.list_knowledge_bases()
        if kb.get("name") == name and kb.get("is_system") is True
    ]

    if append and matches:
        kb_uuid = matches[0].get("uuid")
        if not kb_uuid:
            raise RuntimeError(f"Existing system KB {name!r} is missing uuid")
        if len(matches) > 1:
            logger.warning(
                "Multiple system KBs named %r; using %s", name, kb_uuid
            )
        logger.info("Using existing system KB %r (%s)", name, kb_uuid)
        return kb_uuid

    for kb in matches:
        kb_uuid = kb.get("uuid")
        if not kb_uuid:
            continue
        logger.info("Deleting existing system KB %r (%s)", name, kb_uuid)
        if not dry_run:
            client.delete_knowledge_base(kb_uuid)

    if dry_run:
        action = "reuse or create" if append else "recreate"
        logger.info("[dry-run] Would %s system KB %r", action, name)
        return None

    created = client.create_system_knowledge_base(name)
    kb_uuid = created.get("uuid")
    if not kb_uuid:
        raise RuntimeError(f"Created KB missing uuid: {name}")
    logger.info("Created system KB %r (%s)", name, kb_uuid)
    return kb_uuid


def retry_failed_tasks_for_kb(
    client: BulkImportClient,
    kb_uuid: str,
    failed_task_ids: list[int],
    *,
    poll_interval_seconds: float,
    task_timeout_seconds: float,
    embed_retry_rounds: int,
) -> dict[int, dict[str, Any]]:
    last_status: dict[int, dict[str, Any]] = {}
    for round_index in range(1, embed_retry_rounds + 1):
        if not failed_task_ids:
            break
        logger.info(
            "Retry round %d/%d for %d failed task(s)",
            round_index,
            embed_retry_rounds,
            len(failed_task_ids),
        )
        result = client.retry_failed_documents(kb_uuid)
        queued = int(result.get("queued") or 0)
        if queued == 0:
            logger.info("No failed tasks queued for retry")
            break
        last_status = wait_for_tasks(
            client,
            kb_uuid,
            failed_task_ids,
            poll_interval_seconds=poll_interval_seconds,
            timeout_seconds=task_timeout_seconds,
        )
        failed_task_ids = [
            task_id
            for task_id, payload in last_status.items()
            if payload.get("status") == "failed"
        ]
    return last_status


def import_knowledge_base_directory(
    client: Optional[BulkImportClient],
    kb_dir: Path,
    *,
    kb_name: str | None = None,
    dry_run: bool,
    append: bool,
    upload_batch_size: int,
    process_wave_size: int,
    wave_delay_seconds: float,
    embed_retry_rounds: int,
    poll_interval_seconds: float,
    task_timeout_seconds: float,
    libreoffice_command: str | None,
    stats: ImportStats,
) -> None:
    kb_name = kb_name or kb_dir.name
    logger.info("=== Knowledge base: %s ===", kb_name)

    doc_files = list(kb_dir.glob("*.doc"))
    zip_files = list(kb_dir.glob("*.zip"))
    if doc_files and not libreoffice_command:
        raise RuntimeError(
            f"KB {kb_name!r} has .doc files but LibreOffice (soffice) was not found on PATH"
        )

    if dry_run:
        if append:
            logger.info("[dry-run] Would use or create system KB %r (append)", kb_name)
        else:
            logger.info("[dry-run] Would delete and recreate system KB %r", kb_name)
        for zip_path in zip_files:
            logger.info("[dry-run] Would extract %s", zip_path.name)
        for doc_path in doc_files:
            logger.info("[dry-run] Would convert %s to docx", doc_path.name)
    else:
        if doc_files and libreoffice_command:
            convert_doc_files(kb_dir, libreoffice_command)
        extract_top_level_zip_files(kb_dir)

    upload_paths = collect_uploadable_files(kb_dir)
    if not upload_paths:
        logger.warning("No uploadable files in %s", kb_dir)
        return

    logger.info("Found %d uploadable file(s)", len(upload_paths))
    process_jobs = (len(upload_paths) + process_wave_size - 1) // max(
        1, process_wave_size
    )
    if dry_run:
        logger.info(
            "[dry-run] Phase 1: upload %d file(s) in batches of %d",
            len(upload_paths),
            upload_batch_size,
        )
        logger.info(
            "[dry-run] Phase 2: queue/process %d job(s), up to %d file(s) per job",
            process_jobs,
            process_wave_size,
        )
        for path in upload_paths:
            logger.info("[dry-run] Would upload %s", path.relative_to(kb_dir))
        return

    if client is None:
        raise RuntimeError("API client is required when not in dry-run mode")
    kb_uuid = ensure_system_knowledge_base(
        client, kb_name, dry_run=False, append=append
    )
    assert kb_uuid is not None

    kb_deadline = time.monotonic() + task_timeout_seconds

    logger.info(
        "Phase 1/2: uploading %d file(s) (batch size %d)",
        len(upload_paths),
        upload_batch_size,
    )
    all_upload_results: list[dict[str, Any]] = []
    for batch_index, batch in enumerate(
        _chunked(upload_paths, upload_batch_size), start=1
    ):
        upload_results = client.upload_documents(kb_uuid, batch)
        if len(upload_results) != len(batch):
            raise RuntimeError(
                f"Upload count mismatch: sent {len(batch)}, got {len(upload_results)}"
            )
        all_upload_results.extend(upload_results)
        logger.info(
            "Upload batch %d: %d file(s) (%d/%d total)",
            batch_index,
            len(batch),
            len(all_upload_results),
            len(upload_paths),
        )

    to_process = [
        item for item in all_upload_results if not item.get("skip_processing")
    ]
    skipped = len(all_upload_results) - len(to_process)
    stats.files_skipped_exists += skipped
    if skipped:
        logger.info("Skipped %d file(s) already present in KB", skipped)

    if not to_process:
        logger.info("All files already exist in KB; nothing to process")
        return

    logger.info(
        "Phase 2/2: processing %d file(s), %d per job (sequential queue on server)",
        len(to_process),
        process_wave_size,
    )
    all_task_ids: list[int] = []
    final_status: dict[int, dict[str, Any]] = {}
    total_jobs = (len(to_process) + process_wave_size - 1) // max(1, process_wave_size)

    for job_index, process_batch in enumerate(
        _chunked_upload_results(to_process, process_wave_size), start=1
    ):
        remaining = kb_deadline - time.monotonic()
        if remaining <= 0:
            raise TimeoutError(
                f"KB {kb_name!r} import exceeded --task-timeout ({task_timeout_seconds}s)"
            )

        names = ", ".join(item.get("file_name", "?") for item in process_batch)
        logger.info(
            "Process job %d/%d (%d file(s)): %s",
            job_index,
            total_jobs,
            len(process_batch),
            names,
        )

        tasks = client.process_documents(kb_uuid, process_batch)
        job_task_ids = [
            int(task["task_id"]) for task in tasks if task.get("task_id") is not None
        ]
        if len(job_task_ids) != len(process_batch):
            raise RuntimeError("Process started but task id count mismatch")
        all_task_ids.extend(job_task_ids)

        job_status = wait_for_tasks(
            client,
            kb_uuid,
            job_task_ids,
            poll_interval_seconds=poll_interval_seconds,
            timeout_seconds=int(remaining),
        )
        final_status.update(job_status)

        if job_index < total_jobs and wave_delay_seconds > 0:
            time.sleep(wave_delay_seconds)

    failed_task_ids = [
        task_id
        for task_id in all_task_ids
        if final_status.get(task_id, {}).get("status") == "failed"
    ]
    if failed_task_ids and embed_retry_rounds > 0:
        remaining = max(60, int(kb_deadline - time.monotonic()))
        retry_status = retry_failed_tasks_for_kb(
            client,
            kb_uuid,
            failed_task_ids,
            poll_interval_seconds=poll_interval_seconds,
            task_timeout_seconds=remaining,
            embed_retry_rounds=embed_retry_rounds,
        )
        final_status.update(retry_status)
        failed_task_ids = [
            task_id
            for task_id in all_task_ids
            if final_status.get(task_id, {}).get("status") == "failed"
        ]

    stats.files_uploaded += len(all_task_ids) - len(failed_task_ids)
    stats.files_failed += len(failed_task_ids)
    if failed_task_ids:
        sample = failed_task_ids[:5]
        raise RuntimeError(
            f"{len(failed_task_ids)} processing task(s) failed "
            f"(sample task ids: {sample})"
        )


def discover_knowledge_base_dirs(root: Path) -> list[Path]:
    if not root.is_dir():
        raise NotADirectoryError(f"Import root is not a directory: {root}")
    directories = [
        path
        for path in sorted(root.iterdir())
        if path.is_dir() and not path.name.startswith(".")
    ]
    return directories


def _strip_wrapping_quotes(value: str) -> str:
    """Remove quotes users often paste with paths (e.g. '/path/to/dir')."""
    text = value.strip()
    while len(text) >= 2 and text[0] == text[-1] and text[0] in ("'", '"'):
        text = text[1:-1].strip()
    return text


def _prompt_text(label: str, *, required: bool = True) -> str:
    while True:
        value = _strip_wrapping_quotes(input(f"{label}: "))
        if value or not required:
            return value
        print("  不能为空，请重新输入。")


def _prompt_path(label: str) -> Path:
    while True:
        raw = _prompt_text(label)
        path = Path(_strip_wrapping_quotes(raw)).expanduser().resolve()
        if path.is_dir():
            return path
        print(f"  不是有效目录: {path}")


def _prompt_password(label: str) -> str:
    while True:
        value = getpass.getpass(f"{label}: ").strip()
        if value:
            return value
        print("  不能为空，请重新输入。")


def resolve_import_inputs(args: argparse.Namespace) -> argparse.Namespace:
    """Fill root / username / password from prompts when omitted on CLI."""
    if args.root is None:
        print("未指定 --root，请输入导入根目录（其下每个一级子文件夹对应一个系统知识库）。")
        print("  提示：直接粘贴路径即可，不必加引号。")
        args.root = _prompt_path("导入根目录")
    else:
        args.root = Path(_strip_wrapping_quotes(str(args.root))).expanduser().resolve()

    if not args.username:
        print("未指定超管用户名，请输入（也可用 --username 或 BULK_IMPORT_USERNAME）。")
        args.username = _prompt_text("超管用户名")

    if not args.password:
        print("未指定密码，请输入（输入时不回显；也可用 --password 或 BULK_IMPORT_PASSWORD）。")
        args.password = _prompt_password("超管密码")

    return args


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Bulk import local folders as system knowledge bases.",
    )
    parser.add_argument(
        "--root",
        type=Path,
        default=None,
        help="Root directory; each immediate subdirectory becomes one system KB. "
        "Omit to type at runtime.",
    )
    parser.add_argument(
        "--api-base",
        default=os.environ.get("BULK_IMPORT_API_BASE", "http://127.0.0.1:8000"),
        help="API origin (default: BULK_IMPORT_API_BASE or http://127.0.0.1:8000).",
    )
    parser.add_argument(
        "--username",
        default=os.environ.get("BULK_IMPORT_USERNAME"),
        help="Superuser username (or BULK_IMPORT_USERNAME).",
    )
    parser.add_argument(
        "--password",
        default=os.environ.get("BULK_IMPORT_PASSWORD"),
        help="Superuser password (or BULK_IMPORT_PASSWORD).",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="List actions without calling upload/process or deleting KBs.",
    )
    parser.add_argument(
        "--append",
        action="store_true",
        help="Keep existing system KB with the same name; only add new documents.",
    )
    parser.add_argument(
        "--flat",
        action="store_true",
        help="Treat --root as a single KB folder (requires --kb-name).",
    )
    parser.add_argument(
        "--kb-name",
        default=None,
        help="System KB name when using --flat (ignored otherwise).",
    )
    parser.add_argument(
        "--upload-batch-size",
        type=int,
        default=DEFAULT_UPLOAD_BATCH,
        help=f"Files per upload request (default: {DEFAULT_UPLOAD_BATCH}).",
    )
    parser.add_argument(
        "--process-wave-size",
        type=int,
        default=DEFAULT_PROCESS_WAVE_SIZE,
        help=(
            "After all uploads finish, call process with this many files per job "
            f"(default: {DEFAULT_PROCESS_WAVE_SIZE} = one file at a time). "
            "Each job is queued then processed sequentially on the server."
        ),
    )
    parser.add_argument(
        "--http-timeout",
        type=float,
        default=DEFAULT_HTTP_TIMEOUT_SECONDS,
        help=(
            "HTTP client timeout in seconds for API calls including delete/list "
            f"(default: {int(DEFAULT_HTTP_TIMEOUT_SECONDS)})."
        ),
    )
    parser.add_argument(
        "--wave-delay",
        type=float,
        default=DEFAULT_WAVE_DELAY_SECONDS,
        help="Seconds to pause between waves (default: 1).",
    )
    parser.add_argument(
        "--embed-retry-rounds",
        type=int,
        default=DEFAULT_EMBED_RETRY_ROUNDS,
        help=(
            "After import, call retry-failed this many times for transient 502s "
            f"(default: {DEFAULT_EMBED_RETRY_ROUNDS})."
        ),
    )
    parser.add_argument(
        "--poll-interval",
        type=float,
        default=DEFAULT_POLL_INTERVAL_SECONDS,
        help="Seconds between task status polls.",
    )
    parser.add_argument(
        "--task-timeout",
        type=int,
        default=DEFAULT_TASK_TIMEOUT_SECONDS,
        help="Max seconds to wait for vectorization per KB.",
    )
    return parser.parse_args()


def main() -> int:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s",
    )
    args = parse_args()
    args = resolve_import_inputs(args)

    root = args.root
    if args.flat:
        if not args.kb_name:
            logger.error("--flat requires --kb-name")
            return 1
        kb_dirs = [root]
        kb_name_overrides = {root: args.kb_name}
    else:
        kb_dirs = discover_knowledge_base_dirs(root)
        kb_name_overrides = {}
        if not kb_dirs:
            logger.error(
                "No subdirectories under %s. Use --flat --kb-name for a single folder.",
                root,
            )
            return 1

    libreoffice_command = find_libreoffice_command()
    if libreoffice_command:
        logger.info("LibreOffice command: %s", libreoffice_command)
    else:
        logger.warning("LibreOffice not found; .doc conversion will fail if .doc files exist")

    stats = ImportStats(knowledge_bases_total=len(kb_dirs))
    logger.info("Import root: %s (%d KB folder(s))", root, len(kb_dirs))

    if args.dry_run:
        for kb_dir in kb_dirs:
            try:
                import_knowledge_base_directory(
                    client=None,
                    kb_dir=kb_dir,
                    kb_name=kb_name_overrides.get(kb_dir),
                    dry_run=True,
                    append=args.append,
                    upload_batch_size=args.upload_batch_size,
                    process_wave_size=args.process_wave_size,
                    wave_delay_seconds=args.wave_delay,
                    embed_retry_rounds=args.embed_retry_rounds,
                    poll_interval_seconds=args.poll_interval,
                    task_timeout_seconds=args.task_timeout,
                    libreoffice_command=libreoffice_command,
                    stats=stats,
                )
                stats.knowledge_bases_ok += 1
            except Exception as exc:
                stats.knowledge_bases_failed += 1
                message = f"{kb_dir.name}: {exc}"
                stats.errors.append(message)
                logger.exception("Dry-run failed for %s", kb_dir.name)
        _print_summary(stats, dry_run=True)
        return 0 if stats.knowledge_bases_failed == 0 else 1

    check_api_reachable(args.api_base)
    logger.info("API reachable: %s", _normalize_api_base(args.api_base))
    token = login(args.api_base, args.username, args.password)
    client = BulkImportClient(args.api_base, token, timeout=args.http_timeout)

    try:
        for kb_dir in kb_dirs:
            try:
                import_knowledge_base_directory(
                    client=client,
                    kb_dir=kb_dir,
                    kb_name=kb_name_overrides.get(kb_dir),
                    dry_run=False,
                    append=args.append,
                    upload_batch_size=args.upload_batch_size,
                    process_wave_size=args.process_wave_size,
                    wave_delay_seconds=args.wave_delay,
                    embed_retry_rounds=args.embed_retry_rounds,
                    poll_interval_seconds=args.poll_interval,
                    task_timeout_seconds=args.task_timeout,
                    libreoffice_command=libreoffice_command,
                    stats=stats,
                )
                stats.knowledge_bases_ok += 1
            except Exception as exc:
                stats.knowledge_bases_failed += 1
                message = f"{kb_dir.name}: {exc}"
                stats.errors.append(message)
                logger.exception("Import failed for %s", kb_dir.name)
    finally:
        client.close()

    _print_summary(stats, dry_run=False)
    return 0 if stats.knowledge_bases_failed == 0 else 1


def _print_summary(stats: ImportStats, *, dry_run: bool) -> None:
    mode = "DRY RUN" if dry_run else "IMPORT"
    logger.info(
        "%s complete: %d/%d KB ok, uploaded=%d, skipped_exists=%d, file_failures=%d",
        mode,
        stats.knowledge_bases_ok,
        stats.knowledge_bases_total,
        stats.files_uploaded,
        stats.files_skipped_exists,
        stats.files_failed,
    )
    for error in stats.errors:
        logger.error("  %s", error)


if __name__ == "__main__":
    raise SystemExit(main())
