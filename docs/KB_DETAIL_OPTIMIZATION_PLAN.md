# 知识库详情与文档列表优化计划

## 背景

- 列表接口 `GET /api/knowledge-base` 已优化为 `document_count` + 单 SQL 聚合。
- 详情 `GET /api/knowledge-base/{uuid}` 仍全量加载 `documents` + 全部 `processing_tasks`，大库时慢。
- 详情页存在重复请求：页头与 `DocumentList` 各打一次同一接口。

**RAG 检索**走向量库（Chroma `kb_{id}`），与文档列表 REST 分页无关。

## 目标

| 指标 | 目标 |
|------|------|
| 详情首屏 | 仅 KB 元数据 + `document_count`，无嵌套文档 |
| 文档列表 | 分页 + 服务端文件名搜索 |
| 列表项 payload | 仅 `latest_task`，不含全量任务历史 |
| 前端请求 | 详情页单次元数据请求，文档独立分页拉取 |

## 阶段与任务

### 阶段 1：API 契约（后端）

1. `KnowledgeBaseDetailResponse`：`KnowledgeBaseListItem` 同级字段（含 `document_count`），无 `documents`。
2. `GET /{uuid}` 改为返回 `KnowledgeBaseDetailResponse`。
3. `DocumentListItem` + `DocumentListPage`（`items`, `total`, `skip`, `limit`）。
4. `GET /{uuid}/documents?skip=&limit=&q=`：分页列表 + 每文档最新一条 `latest_task`。
5. `list_kb_documents()`：DB 排序/过滤 + 批量查 latest task（2～3 条 SQL/页）。
6. `POST/PUT` 仍可用原 `KnowledgeBaseResponse`（`documents=[]`）。

### 阶段 2：前端

1. `knowledge/[id]/page.tsx`：只请求元数据；`canWrite`/`kbName` 下传 `DocumentList`。
2. `document-list.tsx`：调用分页文档 API；搜索 debounce 传 `q`；翻页控件。
3. 任务状态合并逻辑兼容 `latest_task`。
4. `answer.tsx` / `test-retrieval`：仅依赖 `name` 等元数据，无需改动或仅类型调整。

### 阶段 3：测试与文档

1. API：`test_kb_documents.py`（分页、搜索、latest_task、详情无 documents）。
2. Web：`knowledge-base-documents.test.ts`（URL/参数构建）。
3. 本计划文档随实现更新「已完成」勾选。

## 非目标（本期不做）

- 向量检索逻辑变更。
- 文档列表虚拟滚动（文档极多时可后续加）。
- Dashboard `test-token` 与列表并行（另项优化）。

## 兼容性

- 破坏性：`GET /{uuid}` 不再返回 `documents`；依赖全量嵌套的客户端需改调 `GET /{uuid}/documents`。
- 单文档详情 `GET /{uuid}/documents/{id}` 不变。

## 验收

- [x] 详情页 Network：1 次轻量 `GET /{uuid}` + 分页 `GET /{uuid}/documents`。
- [x] 大库详情不再拉全量 `documents` / 全量 `processing_tasks`（按页 50 条 + `latest_task`）。
- [x] `pytest tests/test_kb_documents.py tests/test_kb_list.py` 通过。
- [x] `jest knowledge-base-documents` / `knowledge-base-list` 通过。

## 已实现 API 摘要

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/api/knowledge-base/{uuid}` | `KnowledgeBaseDetailResponse`（`document_count`，无 `documents`） |
| GET | `/api/knowledge-base/{uuid}/documents` | `skip`（默认 0）、`limit`（默认 50，最大 200）、`q`（文件名子串） |

## 已实现前端摘要

- `knowledge/[id]/page.tsx`：仅拉 KB 元数据；`canWrite` 传给 `DocumentList`。
- `document-list.tsx`：分页 + 防抖搜索；展示 `totalCount`；翻页控件。
