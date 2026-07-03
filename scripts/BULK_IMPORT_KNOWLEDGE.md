# 批量导入系统知识库

脚本：`scripts/bulk_import_knowledge.py`

将本地目录批量导入为 **系统级知识库**（`is_system=true`），并走与 Web 相同的上传与向量化流程。

## 目录约定

`--root` 下 **严格一层子目录**，每个子目录名 = 知识库名称：

```text
data/kb-import/
  产品手册/
    a.pdf
    资料.zip          # 仅处理该 KB 目录顶层的 .zip
    旧版.doc          # 需本机安装 LibreOffice，转为 .docx 后上传
  合规制度/
    policy.md
```

- 子目录内的 `.pdf` / `.docx` / `.txt` / `.md` 会递归收集并上传。
- **覆盖策略**：默认若已存在同名 `is_system` 知识库，先 **DELETE** 再 **CREATE** 后导入（整库替换）。加 `--append` 则保留已有库，仅追加新文档。
- **单库模式**：`--flat --kb-name <名称> --root <文档目录>`，将 `--root` 内文件直接导入一个系统知识库（不必再套一层子目录）。
- **两阶段**：先 **全部 upload**（分批 multipart），再 **逐个 process**（默认每次 1 个文件，等完成后再下一个；服务端同批内也顺序向量化）。
- 顶层 `.zip` 解压到同名子文件夹（如 `资料.zip` → `资料/`）。
- 不支持直接上传：`.zip`、`.doc`（会先转换/解压）。

## 前置条件

1. API 已启动（本机默认 `http://127.0.0.1:8000`）。在项目根目录执行 `pnpm dev` 或 `pnpm dev:app`，确认：
   `curl http://127.0.0.1:8000/api/health` 返回 `{"status":"healthy",...}`。
   若 `localhost:8000` 出现 502，请改用 `--api-base http://127.0.0.1:8000`（脚本已默认此地址）。
2. 使用 **超级管理员** 账号（创建/写入系统知识库需要 `is_superuser`）。
3. 本机安装 LibreOffice（提供 `soffice` 或 `libreoffice` 命令），存在 `.doc` 时必需。
4. Python 依赖：在 `apps/api` 虚拟环境中执行（已含 `httpx`）。

## 本机运行

也可在项目根目录用 pnpm（自动选用 `apps/api/.venv`）：

```bash
pnpm bulk-import-kb:dry-run -- --root ./data/kb-import --username turing --password '***'
pnpm bulk-import-kb -- --root ./data/kb-import --username turing --password '***'
```

### 交互式（推荐）

不传 `--root` / `--username` / `--password` 时，脚本会依次提示输入（密码不回显）。路径可直接粘贴，不必加引号（若带了引号会自动去掉）：

```bash
cd apps/api
source .venv/bin/activate   # 或你的 venv 路径

python ../../scripts/bulk_import_knowledge.py --dry-run   # 预览
python ../../scripts/bulk_import_knowledge.py             # 正式导入
```

也可只传部分参数，其余在运行时输入，例如只指定目录：

```bash
python ../../scripts/bulk_import_knowledge.py --root /path/to/kb-import
```

### 命令行一次传入

```bash
cd apps/api
source .venv/bin/activate   # 或你的 venv 路径

# 预览
python ../../scripts/bulk_import_knowledge.py \
  --root /path/to/kb-import \
  --username admin \
  --password 'your-password' \
  --dry-run

# 正式导入
python ../../scripts/bulk_import_knowledge.py \
  --root /path/to/kb-import \
  --username admin \
  --password 'your-password'
```

也可用环境变量（便于生产，避免密码出现在命令行历史）：

```bash
export BULK_IMPORT_API_BASE=https://api.example.com
export BULK_IMPORT_USERNAME=admin
export BULK_IMPORT_PASSWORD='***'

python scripts/bulk_import_knowledge.py --root /data/kb-import
```

## 常用参数

| 参数 | 说明 |
|------|------|
| `--root` | 导入根目录；省略则运行时输入 |
| `--username` | 超管用户名；省略则运行时输入（或 `BULK_IMPORT_USERNAME`） |
| `--password` | 超管密码；省略则运行时输入（或 `BULK_IMPORT_PASSWORD`） |
| `--api-base` | API 地址，默认 `http://127.0.0.1:8000` |
| `--dry-run` | 只打印将解压/转换/上传的文件，不调 API |
| `--append` | 保留同名系统知识库，仅追加文档（不删库） |
| `--flat` | 单库模式：`--root` 即文档目录，需配合 `--kb-name` |
| `--kb-name` | 单库模式下的系统知识库名称 |
| `--upload-batch-size` | 阶段一：每批 multipart 上传文件数，默认 10 |
| `--process-wave-size` | 阶段二：每次 `process` 提交的文件数，默认 **1**（一个文件处理完再下一个） |
| `--http-timeout` | HTTP 超时（含删库、列库），默认 600 秒 |
| `--wave-delay` | 阶段二每个 process 任务之间的暂停秒数，默认 0.5 |
| `--embed-retry-rounds` | 导入结束后调用 `retry-failed` 轮数，默认 2 |
| `--poll-interval` | 向量化任务轮询间隔（秒），默认 3 |
| `--task-timeout` | 单个 KB 整库导入最长时间（秒），默认 7200 |

## 大批量失败（502 / query too long / 500）说明

脚本默认 **先全量上传、再按 `--process-wave-size`（默认 1）逐个 process 并等待完成**，避免一次 `process` 上千文件。任务状态查询按每批 80 个 id 分批 GET。后端对每次 `process` 请求内的任务 **顺序** 向量化，并对 embedding 502 做指数退避重试。

若创建知识库返回 **500**，请确认 API 已重启且 `kb_response.serialize_kb_response` 使用 `kb.uuid`（曾误写 `kb_uuid`）。

仍失败时可：

1. 确认 `curl http://127.0.0.1:11434/api/tags` 与 `ollama list` 正常。
2. 将 `DOCUMENT_PROCESSING_CONCURRENCY=1` 写入 `.env`（Chroma 本地默认已是 1）。
3. 保持 `--process-wave-size 1`，必要时 `--wave-delay 2`。
4. 增大超时：`--http-timeout 1800 --task-timeout 14400`。

## 同步到生产

1. 将 `scripts/bulk_import_knowledge.py` 与本文档一并部署到可访问生产 API 的机器。
2. 在同一机器准备导入数据目录（或通过 rsync/scp 同步到该机器）。
3. 设置 `BULK_IMPORT_API_BASE` 为生产 API 外网/内网地址。
4. 使用生产超管账号执行；建议先 `--dry-run`。
5. 生产机需安装 LibreOffice（若有 `.doc`）。
6. 大库导入时注意 API/Embedding 超时，必要时调大 `--task-timeout`。

## 退出码

- `0`：全部 KB 目录处理成功。
- `1`：参数错误、无子目录、或任一 KB 导入失败（详见日志末尾汇总）。
