# APIKEY 知识库检索 + 工作流调用（对外 SKILL）

本 SKILL 面向**第三方服务端集成**：你可以用 `X-API-Key` 调用本项目的 **知识库检索能力**（RAG 召回）以及 **当前 APIKey 所属用户的工作流**（Workflow）列表/运行/查询运行结果。

> 适用场景：外部系统（客服、工单、CRM、内容后台、自动化平台）需要在不登录 Web 的情况下，安全地调用“用户自己的知识库”和“用户自己的工作流”。

---

## 能力范围

- **知识库**
  - 对指定知识库做相似度检索：返回 `content + metadata + score`
- **对话（由调用方大模型完成）**
  - 本项目仅提供文档召回（retrieval），不提供托管式对话接口
- **工作流**
  - 列出当前用户的工作流
  - 获取工作流详情
  - 触发一次工作流运行（支持非流式 JSON，或 SSE 流式）
  - 查询某次运行的完整步骤与输出

---

## 鉴权

- **Header**
  - `X-API-Key: <YOUR_API_KEY>`
- **错误**
  - `401 API key header missing`
  - `401 Invalid API key`
  - `401 Inactive API key`

说明：API Key 关联到某个用户，所有资源访问都以该用户为边界（仅能访问该用户自己的 KB / Workflow / Runs）。

---

## 基础信息

- **API Base**
  - `http(s)://<your-host>`
- **OpenAPI 对外路由前缀**
  - `/openapi`

---

## 接口一览（OpenAPI / APIKey）

### 1) 知识库检索

**GET** `/openapi/knowledge/{kb_uuid}/query`

- **Query 参数**
  - `query` *(string, required)*：检索问题/关键词
  - `top_k` *(int, optional, default=3)*：召回条数
- **返回**
  - `{ "results": [ { "content": string, "metadata": object, "score": number } ] }`

示例：

```bash
curl -sS \
  -H "X-API-Key: $RAG_API_KEY" \
  "http://localhost:8000/openapi/knowledge/$KB_UUID/query?query=What%20is%20our%20refund%20policy%3F&top_k=3"
```

### 2) 对话接入方式（调用方 LLM：Retrieve-then-Generate）

本项目不暴露 `/openapi/chat/*`。调用方应按如下方式组装对话：

- **步骤**
  - 用本 SKILL 的“知识库检索”接口召回 `top_k` 段上下文
  - 调用方将 `results[*].content` 与必要的 `metadata` 拼接到 prompt
  - 调用方使用**自己的大模型**生成最终回答
  - 调用方可将 `metadata` 用于引用/溯源展示

示例（伪代码）：

```text
contexts = GET /openapi/knowledge/{kb_uuid}/query?query=...&top_k=5
prompt = system + user + contexts(results)
answer = caller_llm.generate(prompt)
return answer (with citations from metadata if needed)
```

### 3) 列出当前用户工作流

**GET** `/openapi/workflows`

- **返回**：`WorkflowDefinitionResponse[]`

示例：

```bash
curl -sS \
  -H "X-API-Key: $RAG_API_KEY" \
  "http://localhost:8000/openapi/workflows"
```

### 4) 获取工作流详情

**GET** `/openapi/workflows/{workflow_uuid}`

示例：

```bash
curl -sS \
  -H "X-API-Key: $RAG_API_KEY" \
  "http://localhost:8000/openapi/workflows/$WORKFLOW_UUID"
```

### 5) 列出工作流最近运行

**GET** `/openapi/workflows/{workflow_uuid}/runs`

示例：

```bash
curl -sS \
  -H "X-API-Key: $RAG_API_KEY" \
  "http://localhost:8000/openapi/workflows/$WORKFLOW_UUID/runs"
```

### 6) 触发一次工作流运行（JSON）

**POST** `/openapi/workflows/{workflow_uuid}/runs`

- **Query 参数**
  - `stream` *(bool, optional, default=false)*：是否以 SSE 流式返回
- **Body**
  - `{"input": { ... }}`（字段由 workflow 模板定义决定）

示例（非流式）：

```bash
curl -sS \
  -H "X-API-Key: $RAG_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"input":{"text":"hello"}}' \
  "http://localhost:8000/openapi/workflows/$WORKFLOW_UUID/runs"
```

示例（SSE 流式）：

```bash
curl -N \
  -H "X-API-Key: $RAG_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"input":{"text":"hello"}}' \
  "http://localhost:8000/openapi/workflows/$WORKFLOW_UUID/runs?stream=true"
```

### 7) 查询某次运行详情（含 steps）

**GET** `/openapi/workflows/runs/{run_uuid}`

示例：

```bash
curl -sS \
  -H "X-API-Key: $RAG_API_KEY" \
  "http://localhost:8000/openapi/workflows/runs/$RUN_UUID"
```

---

## 集成建议（给 Agent / 自动化系统）

- **KB 检索最佳实践**
  - `top_k` 建议 3~8
  - 把返回的 `results[*].metadata` 作为引用/溯源输出（例如文件名、chunk 信息）
- **工作流调用最佳实践**
  - 对交互式体验：用 `stream=true` 读取 SSE
  - 对批处理：用非流式触发运行后，保存 `run_uuid`（从响应里拿），再轮询运行详情接口获取最终输出

---

## 安全注意事项

- **API Key 视同密码**：只在服务端保存；不要下发到浏览器；不要写入日志。
- **最小权限**：如果你的产品需要“只读检索”或“禁止触发工作流”，建议在服务端为 API Key 增加权限字段并在路由里做授权（当前实现以“是否属于该用户”做边界）。

