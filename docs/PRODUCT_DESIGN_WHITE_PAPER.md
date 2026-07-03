# TuringRAG 产品设计白皮书

## 文档信息

| 项目 | 内容 |
|---|---|
| 产品名称 | TuringRAG — 企业级 RAG 智能体平台 |
| 版本 | 0.1.0 |
| 许可证 | Apache License 2.0 |
| 文档日期 | 2026-06-01 |

---

## 一、产品概述

### 1.1 产品定位

TuringRAG 是一个企业级 RAG 智能体平台——既可自托管的知识库问答系统，也是具备自主决策能力的智能体运行时。它允许用户创建私有知识库、上传文档、在对话中基于知识库提问，通过可追溯的引用来源与检索过程透明化来核验回答的可靠性，并支持将检索、生成、工具调用编排为自主执行的智能体工作流。

### 1.2 核心价值

产品的核心价值在于解决大语言模型（LLM）在实际业务应用中的五大痛点：

**知识封闭性。** 通用大模型的知识存在截止日期，且无法覆盖企业内部私有文档和领域知识。TuringRAG 通过将用户文档向量化存储，在对话时动态检索相关片段注入上下文，使大模型的回答建立在用户提供的真实资料之上。

**幻觉不可控。** 大模型在缺乏依据时容易「编造」答案。本系统通过强制引用机制——每一条回答都关联可点击的原文片段——让用户能够随时核实信息的来源与准确性。

**流程不透明。** 传统的「黑盒」问答让用户无从判断检索是否有效。本系统在对话过程中实时展示检索状态面板：从问题改写、向量搜索、片段召回到上下文筛选，每一步的中间结果都可视化呈现。

**能力单一。** 传统 RAG 系统仅为问答工具。TuringRAG 通过工作流引擎和 MCP 协议集成，使系统具备自主决策、工具调用和任务编排的智能体能力，从「被动回答」升级为「主动代理」。

**协作困难。** 企业知识需要团队共享而非仅个人使用。TuringRAG 原生支持多租户架构和 RBAC 权限控制，知识库可跨组织、跨团队共享，权限粒度覆盖知识库级和文档级。

### 1.3 适用场景

- 企业内部文档的智能检索与问答（制度手册、技术文档、合同条款）
- 产品知识库的客户自助服务（FAQ、使用指南、故障排查）
- 研究团队的文献检索与辅助分析
- 教学场景中的课件资料问答
- 法律与合规领域的条款比对与引用
- 自动化知识工作流（定时报告生成、客服回复辅助、合规审核流水线）

---

## 二、设计理念

### 2.1 核心原则

**可自托管（Self-Hosted First）。** 所有组件均可部署在用户自己的服务器上，数据不出域。用户完全掌控文档存储、向量数据和对话记录，满足数据安全和隐私合规要求。

**多租户原生（Multi-Tenant Native）。** 架构层面支持 Organization / Team / Member 三级租户模型，租户间数据通过 `org_id` 行级安全策略严格隔离。跨组织共享、访客模式和邀请机制满足企业协作的多样化需求。

**权限可控（RBAC by Design）。** 内置组织级（Super Admin / Org Admin / Knowledge Manager / Editor / Viewer / API Consumer / Guest）和团队级（Team Admin / Member）角色体系，权限模型覆盖知识库、对话、工作流、模型配置、API Key 和系统管理六大资源域。前端路由守卫和组件级条件渲染确保 UI 与后端权限一致。

**全栈可观测（Fully Observable）。** 构建覆盖 AI 质量层（检索 Recall@K、引用准确率、幻觉率）、应用层（HTTP/LLM/文档处理延迟和错误率）和基础设施层（DB/Chroma/MinIO 健康状态）的三层观测体系。基于 OpenTelemetry 的分布式追踪、结构化日志关联 ID 和 Prometheus 指标采集，使运维和产品团队能够实时掌握系统状态。

**开箱即用（Zero-Config Ready）。** 提供完整的 Docker Compose 编排、内建 Chroma 实例、Ollama 离线模型支持和自动化初始化流程。首次启动自动完成数据库迁移、MinIO Bucket 创建和模型连通性检测。引导式上手流程帮助新用户在 5 分钟内完成从安装到首次问答。

**模型与存储无关（Model & Storage Agnostic）。** LLM Provider 和 Embedding Provider 均通过注册表模式管理，向量存储通过 `BaseVectorStore` 抽象，用户可根据成本、性能和隐私需求自由组合，不绑定任何厂商。

**智能体原生（Agent-Native）。** TuringRAG 不仅是一个问答系统，更是一个智能体运行时平台。对话引擎内建了感知-决策-执行-反馈循环：感知用户意图和检索上下文、决策是否需要补充工具调用或多轮检索、执行检索/LLM/外部 API 的编排调度、根据结果质量决定是否迭代优化。工作流引擎在此基础上进一步支持将智能体行为固化为可复用、可调度的自动化管线。

**可扩展（Extensible）。** 提供标准化的 API Key 接口供第三方服务调用检索能力；工作流引擎支持用户通过可视化编辑器构建自定义的检索-生成自动化管线；MCP 协议双层集成使系统既能调用外部工具也能被外部客户端消费。

### 2.2 智能体架构

TuringRAG 的智能体设计围绕四个核心层次展开：

**感知层（Perception）。** 智能体通过多模态理解模块感知输入内容——不仅是文本，还包括图片中的文字和视觉信息、视频中的时序内容。检索状态面板将智能体的「思考过程」实时可视化，让用户理解智能体每一步决策的依据。

**决策层（Decision）。** 智能体内建了一个轻量级的规划-推理循环。面对复杂查询时，它能够自主判断：是否需要将问题拆解为多个子问题？是否需要调用外部工具（MCP 工具、网页搜索、数据库查询）？检索结果质量不足时是否需要改写查询重新检索？这些决策由 LLM 驱动，但受系统级护栏（置信度阈值、工具白名单、速率限制）约束。

**执行层（Execution）。** 智能体的执行能力通过工作流引擎实现——检索步骤、LLM 步骤、条件分支、HTTP 调用、MCP 工具调用可视化为可拖拽的节点图。工作流支持定时触发、Webhook 触发和手动触发，执行结果包含完整的追溯链。

**反馈层（Feedback）。** 每次执行后，智能体对结果质量进行自评估。检索质量不足时自动触发查询改写和重新检索；回答质量不佳时调整提示词策略。用户 👍/👎 反馈被纳入质量评估闭环，持续优化检索和生成策略。

```mermaid
flowchart TB
    subgraph 感知层
        A[用户输入] --> B[多模态解析]
        B --> C[意图识别]
    end

    subgraph 决策层
        C --> D{需要工具?}
        D -->|是| E[工具选择与调度]
        D -->|否| F[直接检索]
        E --> G[MCP工具调用]
        G --> H[结果整合]
        F --> H
    end

    subgraph 执行层
        H --> I[工作流引擎编排]
        I --> J[检索/生成/格式化]
        J --> K[引用标注与输出]
    end

    subgraph 反馈层
        K --> L[结果质量评估]
        L -->|不足| C
        L -->|满足| M[返回用户]
    end
```

### 2.3 设计约束

- **多语言支持**：前端用户界面默认支持中文和英文，所有文案通过国际化机制管理
- **模型无关性**：对话模型与向量模型均通过统一的 Provider 抽象层接入，不锁定特定厂商
- **存储可替换性**：向量存储支持 Chroma、Qdrant 和 Milvus 三种后端，文件存储基于 S3 兼容协议（MinIO）
- **格式无界性**：支持 PDF、DOCX、XLSX、PPTX、Markdown、TXT、CSV、HTML、JSON、XML、EPUB、RTF、PNG、JPG、GIF、BMP、TIFF、WebP、SVG、MP4、AVI、MOV、MKV、WebM、FLV 等 20+ 格式
- **开发体验优先**：提供一键启动的本地开发环境（`pnpm dev`），内建 Chroma 实例，无需复杂配置即可运行

---

## 三、系统架构

### 3.1 整体架构

系统采用前后端分离的微服务架构，通过 Docker Compose 编排部署。接入层提供三通道并行访问：Web 控制台、Skills 插件体系、以及对外开放的标准化 API 接口。

```
┌──────────────────────────────────────────────────────────────┐
│                         接入层 (三通道并行)                      │
│  ┌──────────────────┐ ┌──────────────────┐ ┌──────────────┐  │
│  │   Web 控制台       │ │  Skills / 插件    │ │  对外开放接口   │  │
│  │ Next.js App Router │ │ 工作流模版/技能    │ │ OpenAI兼容API │  │
│  │ React 18 + TS     │ │ 五大预置场景       │ │ MCP 服务端    │  │
│  │ Tailwind + shadcn │ │ 用户自定义注册     │ │ API Key 检索  │  │
│  └────────┬─────────┘ └────────┬─────────┘ └──────┬───────┘  │
└───────────┼────────────────────┼──────────────────┼──────────┘
            │                    │                  │
            └────────────────────┼──────────────────┘
                                 │ HTTP/SSE
┌────────────────────────────────▼─────────────────────────────┐
│                       API 层 (apps/api)                        │
│                   FastAPI + Uvicorn (Python)                    │
│                                                               │
│  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐       │
│  │ JWT 认证  │ │ 知识库API │ │ 对话+RAG │ │ 工作流引擎│       │
│  └──────────┘ └──────────┘ └──────────┘ └──────────┘       │
│  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐       │
│  │ MCP服务端│ │ MCP客户端│ │ 模型配置 │ │ API Key  │       │
│  └──────────┘ └──────────┘ └──────────┘ └──────────┘       │
│  ┌──────────┐ ┌──────────┐ ┌────────────────────────┐      │
│  │ RBAC授权 │ │多租户隔离│ │   文档处理流水线         │      │
│  └──────────┘ └──────────┘ └────────────────────────┘      │
└────────────────────┬──────────────────────────────────────────┘
                     │
┌────────────────────▼──────────────────────────────────────────┐
│                         数据层                                  │
│  ┌──────────────┐ ┌──────────────┐ ┌──────────────────┐      │
│  │ PostgreSQL   │ │ 对象存储      │ │ Chroma/Qdrant/   │      │
│  │ 元数据+全文索引│ │ (S3 兼容)     │ │ Milvus (向量)     │      │
│  └──────────────┘ └──────────────┘ └──────────────────┘      │
│  ┌──────────────┐ ┌────────────────────────────────────┐     │
│  │ Redis (缓存) │ │   OpenTelemetry + Prometheus        │     │
│  └──────────────┘ └────────────────────────────────────┘     │
└──────────────────────────────────────────────────────────────┘
```

### 3.2 仓库结构

项目采用 pnpm + Turborepo 的 Monorepo 管理模式：

```text
rag-web-ui/
├── apps/
│   ├── web/       — Next.js 前端 (React 18, TypeScript, Tailwind CSS, shadcn/ui)
│   └── api/       — FastAPI 后端 (Python 3.11+, SQLAlchemy, Alembic, LangChain)
├── docs/          — 项目文档
├── scripts/       — 部署脚本与工具
└── docker-compose*.yml  — 容器编排
```

### 3.3 服务间通信

前端与后端之间通过 HTTP REST API 和 SSE（Server-Sent Events）流进行通信：

- **REST API**：知识库管理、文档上传、配置变更等 CRUD 操作，前缀 `/api/*`
- **SSE 流**：对话过程采用 Vercel AI Data Stream 协议，流式传输回答文本、引用信息和检索状态事件
- **API Key 接口**：为外部系统提供独立的 `/openapi/knowledge/:kb_uuid/query` 检索端点，使用 `X-API-Key` 头认证
- **MCP 协议**：系统同时作为 MCP 服务端（暴露工具给外部 AI 客户端）和 MCP 客户端（调用外部 MCP 服务）

后端与数据层之间的连接：

- PostgreSQL 通过 SQLAlchemy ORM 访问，同时承载全文检索（`tsvector` + `zhparser` 中文分词）
- MinIO 通过官方 Python SDK 操作对象存储
- Chroma 使用 `chromadb.HttpClient` 通过 HTTP 协议通信；Qdrant 支持 REST 和 gRPC 两种模式
- 对外部 LLM/Embedding 服务通过 LangChain 的标准接口调用，统一封装在 Provider 工厂层
- OpenTelemetry SDK 嵌入所有服务，统一上报至可观测后端

---

## 四、功能模块设计

### 4.1 用户与认证

**注册与登录。** 用户通过邮箱和密码注册账户，密码策略强制最小长度和复杂度。登录成功后颁发 JWT Token，默认有效期为 7 天（可通过 `ACCESS_TOKEN_EXPIRE_MINUTES` 配置）。

**Token 续期与状态检测。** 前端通过 Axios 拦截器自动附加 Authorization 头，Token 过期后引导用户重新登录。

**多用户隔离。** 每个用户拥有独立的知识库、对话历史、模型配置和 API Key 命名空间，数据库通过 `user_id` 外键实现严格的用户级隔离。多租户模式下进一步通过 `org_id` 实现组织级隔离。

### 4.2 多租户架构

**租户隔离。** 所有核心资源（知识库、文档、分块、对话、工作流、API Key）通过 `tenant_id` 进行严格隔离，确保租户间数据完全不可见。架构设计天然适合 SaaS 多租户部署模式，单一实例可服务成百上千个独立组织。

**组织模型。** 系统支持 Organization / Team / Member 三级租户结构。每个组织拥有独立的资源命名空间，租户间数据严格隔离。

**数据隔离策略。** 默认采用行级隔离（Row-Level Security），通过 API 中间件自动注入 `org_id` 过滤条件。企业版支持可选的 PostgreSQL Schema 级隔离，满足金融、医疗等高合规要求场景。

**跨组织协作。** 支持邀请机制（通过邮箱邀请成员加入组织）、访客模式（外部协作者仅能访问被授权的特定资源）和跨组织共享（知识库可设置为 public 或通过共享链接暴露）。

### 4.3 RBAC 角色访问控制

**组织级角色体系：**

| 角色 | 权限范围 | 典型职责 |
|---|---|---|
| **Super Admin** | 全平台 | 管理所有组织、系统配置、审计日志 |
| **Org Admin** | 所属组织全部 | 成员管理、计费、组织设置、安全策略 |
| **Knowledge Manager** | 知识库管理域 | 创建/编辑/删除知识库、文档上传审核、检索策略配置 |
| **Editor** | 内容编辑域 | 上传文档、编辑分块、创建对话、构建工作流 |
| **Viewer** | 只读 | 查看知识库、参与对话、导出内容 |
| **API Consumer** | 仅 API | 通过 API Key 调用检索接口，无控制台访问权限 |
| **Guest** | 受限访问 | 仅访问被授权的特定资源 |

**团队级角色：** Team Admin（管理团队成员、配置团队级资源）和 Team Member（访问团队共享资源）。

**权限执行。** 权限模型采用用户-角色-文档三级控制，粒度精确到 Chunk 级别——可限制特定用户或角色仅访问文档中的部分分块，满足合规场景下的细粒度数据管控需求。API 层在 JWT 认证后，由 RBAC 中间件根据用户的角色集合与请求的资源操作（`resource:action`）进行匹配。前端通过 `usePermission` hook 实现路由守卫和组件级条件渲染。

**权限矩阵（摘要）：**

```
                     │ 知识库 │ 对话 │ 工作流 │ 模型配置 │ API Key │ 成员管理 │
─────────────────────┼───────┼─────┼───────┼─────────┼────────┼─────────┤
Org Admin            │  ✅   │ ✅  │  ✅   │   ✅    │  ✅    │   ✅    │
Knowledge Manager    │  ✅   │ ✅  │  ✅   │   ❌    │  ✅    │   ❌    │
Editor               │  ✅*  │ ✅  │  ✅   │   ❌    │  ✅    │   ❌    │
Viewer               │  👁   │ 👁  │  👁   │   👁    │  👁    │   ❌    │
API Consumer         │  ❌   │ ❌  │  ❌   │   ❌    │  ❌    │   ❌    │
Guest                │  👁** │ 👁  │  ❌   │   ❌    │  ❌    │   ❌    │

✅ 完全权限  ✅* 编辑（不可删除知识库）  👁 只读  👁** 仅授权资源  ❌ 无权限
```

### 4.4 知识库管理

**知识库创建与编辑。** 用户可创建多个知识库，每个知识库支持自定义名称、图标（预设图标库）和颜色标识。知识库作为文档的逻辑分组单元，也是对话中选择检索范围的基本单位。

**文档上传。** 支持 PDF、DOCX、XLSX、PPTX、Markdown、TXT、CSV、HTML、JSON、XML、EPUB、RTF 等文档格式，PNG、JPG、GIF、BMP、TIFF、WebP、SVG 等图片格式，以及 MP4、AVI、MOV、MKV、WebM、FLV 等视频格式——共计 20+ 种格式。前端提供拖拽上传区域、文件列表预览和上传进度指示。文件通过 MinIO 对象存储持久化。

**统一处理管线。** 文件上传后自动识别格式（magic bytes + 扩展名双重验证），根据内容类型路由到对应的解析 Loader：

```
文件上传 → 格式自动识别 → 文档/图片/视频解析 Loader
    → 统一内容模型 (ParsedDocument) → 格式感知分块引擎
    → 多路索引 (文本向量化 / 视觉向量化 / 全文索引)
    → 多模态向量库
```

**文档处理流水线。** 文档上传后进入异步处理队列：

```mermaid
flowchart LR
    A[解析文档] --> B[文本分块]
    B --> C[生成 Embedding]
    C --> D[写入向量库]
    D --> E[全文索引]
    D --> F[标记完成]
```

处理过程通过进度百分比（0-100）实时反馈给前端，用户可在知识库详情页查看每个文档的处理状态（pending / processing / completed / failed），失败时支持一键重新处理。

**图片理解管线。** 每张图片经过三路并行处理：PaddleOCR/Tesseract 文字提取 → 多模态 LLM（GPT-4V / Claude Vision / Qwen-VL）视觉描述生成 → CLIP/SigLIP 视觉 Embedding 向量化。

**视频解析管线。** 视频经 FFmpeg 关键帧提取（支持固定间隔/场景切换检测/语义密度采样三种策略），帧图经 OCR + 视觉描述处理，音频轨道经 Whisper 语音转写，最终生成带时间轴索引的时序分块（Temporal Chunk），检索时可精确跳转到视频对应时间位置。

**OCR 回退。** 扫描版 PDF 和无文字层图片自动启用 OCR 管线：PaddleOCR 文字识别 → 版面分析（文字/表格/图片区域检测）→ 表格结构化还原 → LLM 后处理纠正 OCR 错误。

### 4.5 Chunk 级精细管理

文档分块是 TuringRAG 中的一等可管理实体，而非临时的处理中间产物：

| 功能 | 说明 |
|---|---|
| 分块浏览 | 以列表/卡片形式查看文档全部分块，支持分页和搜索 |
| 分块编辑 | 修改分块文本内容、合并相邻分块、拆分过长文本 |
| 分块删除 | 删除低质量或冗余分块，同步清理向量库 |
| 重新向量化 | 对编辑后的分块重新生成 Embedding 并更新向量库 |
| 分块标签 | 为分块添加自定义标签（如「核心定义」「操作步骤」「注意事项」） |
| 分块关联 | 建立分块间的引用关系，在分块关系图中可视化 |
| 质量评估 | 自动质量评分 + 人工标注，识别低质量内容 |

### 4.6 对话引擎

**多知识库对话。** 用户在发起对话时可选择一个或多个知识库作为检索范围，系统将跨库检索并合并结果。

**流式回答与图文混合回复。** 回答内容通过 SSE 流式推送到前端。多模态 LLM 可在回答中引用原始图片（内联缩略图）、视频时间戳（点击跳转播放）、Mermaid/SVG 图表（即时渲染）和交互式数据表格，实现图文混合的丰富输出。

**检索状态面板。** 对话过程中，侧边面板实时展示五阶段检索流水线：

1. **问题改写（Rewrite）**：对用户原始问题进行优化改写
2. **向量搜索（Search）**：展示检索查询语句、目标知识库、召回数量
3. **片段召回（Recall）**：列出召回的文档片段及其相似度分数
4. **上下文筛选（Filter）**：展示通过分数阈值筛选后的最终上下文
5. **答案生成（Generate）**：展示构建的提示词和模型生成过程

**引用溯源。** 每一条回答中的引用标记（如 `[1]`, `[2]`）对应一段可点击的原文片段。对于多模态内容，引用可关联到图片区域、视频时间戳或表格单元格。

**对话管理。** 对话历史以列表形式保存在侧边栏，支持重命名和删除。前端基于 ULID 生成对话 ID，确保在未提交到后端前即可开始对话。

### 4.7 模型配置

**对话模型（LLM Config）。** 通过 OpenAI 兼容接口，支持接入任意大语言模型，按部署方式分为四类：

- **通义千问（DashScope）**：Qwen-Max / Qwen-Plus / Qwen-Turbo / Qwen-VL 等阿里云百炼平台模型
- **OpenAI**：GPT-4o / GPT-4 / GPT-3.5 等官方模型
- **开源自部署**：通过 vLLM / Ollama 等推理框架部署的任意模型（DeepSeek、Qwen、Llama、Mistral 等）
- **思考模型**：原生支持 Qwen3、DeepSeek-R1 等思维链模型，在检索状态面板中展示模型的推理过程

所有模型通过统一的 OpenAI 兼容 API 层接入，前端控制台支持用户级动态配置，模型切换即时生效。

**向量模型（Embedding Config）。** 支持多种提供商，特别强化私有部署能力：

- **私有部署**：通过 Ollama / vLLM / Xinference 等推理框架本地部署 BGE-M3（1024 维，多语言）、Nomic-Embed-Text（768 维，轻量）、GTE-Qwen2 等主流向量模型。数据不出域，零外部依赖，满足企业对数据主权和隐私合规的严格要求。
- **云端服务**：OpenAI（text-embedding-ada-002 / text-embedding-3-small / text-embedding-3-large）、DashScope、HuggingFace Inference API 等云端 Embedding 服务。
- **多模态 Embedding**：兼容 CLIP / SigLIP 等多模态 Embedding 模型，用于图片和视频的视觉向量化，支持文本-图片跨模态检索。

所有向量模型通过统一的 Provider 抽象层接入，前端控制台支持用户级动态配置。更换 Embedding 模型需注意向量维度可能改变，此时需重新处理已有文档。

**Rerank 模型。** 支持 BGE-Reranker-v2-m3（BAAI 本地部署）、Cohere Rerank v3、Jina Reranker v2 等交叉编码器模型，对检索候选集进行精细重排序。

### 4.8 API Key 与服务端检索

**API Key 管理。** 用户可创建多个 API Key，每个 Key 关联到特定知识库，支持设置速率限制和到期时间。API Key 用于将检索能力开放给外部系统。

**服务端检索接口：**

```http
GET /openapi/knowledge/:kb_uuid/query?query=...&top_k=3&strategy=hybrid_rrf
X-API-Key: <api-key>
```

响应返回检索到的文档片段、元数据、相似度分数和可选的 Rerank 精排结果。

### 4.9 OpenAI 兼容 API

TuringRAG 提供标准的 OpenAI 兼容对话接口，支持通过 `/v1/chat/completions` 端点直接接入，使已有 OpenAI SDK 或兼容客户端的应用无需修改代码即可切换至 TuringRAG 的 RAG 增强对话能力。

```http
POST /v1/chat/completions
Authorization: Bearer <api-key>
Content-Type: application/json

{
  "model": "turingrag-chat",
  "messages": [{"role": "user", "content": "请基于知识库回答..."}],
  "stream": true,
  "knowledge_bases": ["kb_uuid_1", "kb_uuid_2"]
}
```

接口完整支持流式 SSE 输出和多知识库检索参数，对话过程中同样返回检索状态和引用信息。这意味着任何兼容 OpenAI API 的客户端（ChatBox、Open WebUI、自研应用等）都可以零成本迁移至 TuringRAG，同时获得 RAG 增强能力。

### 4.10 工作流引擎

**可视化编辑器。** 基于 React Flow（@xyflow/react）实现的可拖拽工作流编辑器，支持以下步骤类型：检索步骤（Retrieve）、LLM 步骤（LLM Step）、条件分支（Condition）、格式化步骤（Format）、HTTP 请求步骤（HTTP Request）、MCP 工具调用步骤（MCP Tool）。

**模板变量。** 工作流支持 Jinja2 风格模板语法 `{{ variable }}`，步骤间通过执行上下文传递数据。前一步的输出可作为后续步骤的输入。

**触发方式。** 支持手动触发、定时触发（Cron）和 Webhook 触发三种方式。运行历史记录完整的输入、输出和各步骤的中间结果，支持回溯排查。

### 4.11 RAG 管道可视化

控制台中提供 RAG 管道的图形化展示页面，使用 React Flow 绘制从「用户提问」到「生成回答」的完整流程。节点包含动画效果，直观展示各阶段的数据流转。

---

## 五、检索策略体系

### 5.1 多策略检索架构

TuringRAG 支持向量检索、全文检索、混合检索和 Rerank 重排序四种检索模式，用户可按知识库维度独立配置检索策略。

```
用户查询
    │
    ▼
┌─────────────────────────────────────────────────────┐
│                    查询预处理                         │
│  ┌──────────┐  ┌──────────┐  ┌──────────────────┐  │
│  │ 查询改写   │  │ 关键词提取 │  │ 多模态查询构建    │  │
│  └──────────┘  └──────────┘  └──────────────────┘  │
└─────────────────────┬───────────────────────────────┘
                      │
                      ▼
┌─────────────────────────────────────────────────────┐
│                   多路并行检索                         │
│                                                     │
│  ┌──────────────┐  ┌──────────────┐                 │
│  │  向量检索      │  │  全文检索      │                │
│  │  (Chroma/     │  │  (BM25/       │                │
│  │   Qdrant/     │  │   Elastic-    │                │
│  │   Milvus)     │  │   search)     │                │
│  └──────┬───────┘  └──────┬───────┘                │
│         │                 │                         │
│         ▼                 ▼                         │
│  ┌──────────────────────────────┐                  │
│  │       融合排序 (Fusion)        │                  │
│  │  ┌──────────┐ ┌────────────┐ │                  │
│  │  │ RRF      │ │ 加权分数融合 │ │                  │
│  │  └──────────┘ └────────────┘ │                  │
│  └──────────────┬───────────────┘                  │
└─────────────────┼───────────────────────────────────┘
                  │
                  ▼
┌─────────────────────────────────────────────────────┐
│                  Rerank 重排序 (可选)                  │
│  ┌──────────────────────────────────────────────┐  │
│  │  Cross-Encoder 模型逐对打分                    │  │
│  └──────────────────────────────────────────────┘  │
└─────────────────────┬───────────────────────────────┘
                      │
                      ▼
                最终排序结果 (Top-K)
```

### 5.2 向量检索

基于 Embedding 模型的稠密向量相似度检索，擅长捕捉语义层面的相关性。支持 HNSW 和 IVF 索引优化，可配置索引参数（M, ef_construction, nlist）以平衡检索速度和精度。多模态场景下支持单次查询使用多个向量（文本 + 图像）并行检索后融合。

### 5.3 全文检索

基于 BM25 倒排索引的全文检索，对关键词精确匹配、专业术语和实体名称检索效果优异。在 PostgreSQL 中利用 `tsvector` + `zhparser` 中文分词扩展构建全文索引，避免引入额外的搜索引擎组件。大规模场景可选配 Elasticsearch。

### 5.4 混合检索

支持三种融合策略：

| 策略 | 算法 | 说明 |
|---|---|---|
| **RRF (Reciprocal Rank Fusion)** | `score(d) = Σ 1/(k + rank_i(d))` | 无需分数归一化，k 默认 60 |
| **加权分数融合** | `score(d) = α·vec_score(d) + (1-α)·bm25_score(d)` | 可调语义/关键词权重比 |
| **级联检索** | BM25 粗筛 → 向量精排 | 适用于超大规模语料库 |

### 5.5 Rerank 重排序

检索阶段使用双塔模型（Bi-Encoder）注重召回率和速度，Rerank 阶段使用交叉编码器（Cross-Encoder）对候选集逐对精细打分。支持 BGE-Reranker-v2-m3（本地部署，多语言开源免费）、Cohere Rerank v3（商业 API）和 Jina Reranker v2（多语言开源）。

### 5.6 检索流水线详解

```
用户提问 → 问题改写 → 多路检索(向量+全文) → RRF/加权融合 → Rerank(可选) → 分数过滤 → 上下文构建 → LLM 生成 → 引用标注
```

**问题改写。** 系统根据对话历史上下文，对用户原始问题进行改写优化，提升检索召回质量。

**向量检索。** 默认每个知识库召回 4 条（`DEFAULT_K_PER_KB = 4`），跨知识库合并后最多保留 12 条（`MAX_MERGED_DOCS = 12`）。

**去重合并。** 以 `(kb_uuid, document_id, content[:240])` 三元组作为去重键。

**分数过滤。** 支持 `distance`（分数越低越相关）和 `similarity`（分数越高越相关）两种语义，通过 `RETRIEVAL_SCORE_THRESHOLD` 设定过滤阈值。

**低置信度标记。** 当过滤后无结果或召回数为零时，系统标记 `low_confidence: true` 并附带原因，前端据此展示提示信息，智能体据此决策是否需要改写查询或切换检索策略。

### 5.7 引用标注机制

回答生成阶段，系统为每一段召回的上下文分配唯一的 `citation_id`。LLM 在生成回答时被要求在引用处使用 `[citation_id]` 标记。前端解析后将标记渲染为可点击的引用链接，点击后展开对应的原文片段预览（文本/图片/视频时间戳）。

### 5.8 文档处理并发控制与 Embedding 批处理

为保障 Chroma HTTP 服务稳定性，通过信号量控制并发数（Chroma 默认 1，其他默认 2，可通过 `DOCUMENT_PROCESSING_CONCURRENCY` 调整）。向量化采用批量模式（`EMBED_BATCH_SIZE = 64`），减少 API 调用次数。处理进度通过 7 个里程碑（5/10/15/25/30/55/95/100）分段报告。

---

## 六、MCP 深度集成

### 6.1 双层架构

TuringRAG 同时具备 MCP 客户端和 MCP 服务端双重角色。客户端能力使系统可以调用外部 MCP 工具扩展功能边界；服务端能力使 TuringRAG 的 RAG 检索、文档管理、工作流执行能力可以被外部 AI 客户端（Claude Desktop、Cursor、Continue 等）消费。

### 6.2 服务端能力

通过 MCP 协议暴露以下工具（Tools）和资源（Resources）：

**工具列表：** `knowledge_search`（知识库检索）、`multi_knowledge_search`（跨库检索）、`document_lookup`（文档查询）、`run_workflow`（工作流触发）、`start_rag_chat`（发起 RAG 对话，流式返回）。

**资源列表：** `rag://knowledge-bases`（知识库列表）、`rag://knowledge-bases/{kb_uuid}`（知识库详情）、`rag://chats`（对话历史）、`rag://documents/{id}/chunks`（分块列表）。

**传输协议：** 支持 stdio（本地 CLI 集成）、SSE（远程服务端部署）和 Streamable HTTP（无状态远程调用）三种方式。

### 6.3 客户端能力

TuringRAG 作为 MCP 客户端，可连接外部 MCP 服务（如文件系统、数据库、Slack、邮件系统等），通过工具路由管理器根据用户意图和上下文智能选择调用。工作流引擎中的 `mcp-tool` 步骤类型支持在工作流图中直接编排外部 MCP 工具调用。

**典型场景：**
- **文件系统感知的 RAG**：连接文件系统 MCP 服务，直接引用本地文件发起提问
- **跨平台知识检索**：联合搜索 Slack、Notion、Jira 和私有知识库
- **自动化知识流水线**：Git Webhook → MCP 文件系统读取 → 文档入库 → RAG 检索 → MCP Slack 通知

---

## 七、全栈可观测性

### 7.1 三层观测体系

```
┌──────────────────────────────────────────────────────────┐
│                    AI 质量层                               │
│  ┌────────────┐ ┌────────────┐ ┌────────────────────┐   │
│  │ 检索质量指标 │ │ 回答质量指标 │ │ 用户反馈聚合        │   │
│  │ Recall@K   │ │ 引用准确率  │ │ 👍/👎 分布          │   │
│  │ MRR / NDCG │ │ 幻觉率     │ │ 问题分类趋势         │   │
│  └────────────┘ └────────────┘ └────────────────────┘   │
├──────────────────────────────────────────────────────────┤
│                    应用层                                 │
│  ┌────────────┐ ┌────────────┐ ┌────────────────────┐   │
│  │ HTTP 请求   │ │ LLM 调用    │ │ 文档处理流水线       │   │
│  │ 延迟/状态码 │ │ Token/延迟  │ │ 各阶段耗时/成功率    │   │
│  │ 错误率/QPS  │ │ 模型/提供商 │ │ 队列深度/积压        │   │
│  └────────────┘ └────────────┘ └────────────────────┘   │
├──────────────────────────────────────────────────────────┤
│                   基础设施层                               │
│  ┌────────────┐ ┌────────────┐ ┌────────────────────┐   │
│  │ PostgreSQL │ │ Chroma/    │ │ MinIO              │   │
│  │ 连接池/慢查询│ │ Qdrant 延迟│ │ 存储容量/吞吐        │   │
│  └────────────┘ └────────────┘ └────────────────────┘   │
└──────────────────────────────────────────────────────────┘
```

### 7.2 分布式追踪（OpenTelemetry）

基于 OpenTelemetry 标准实现全链路追踪，支持 OTLP/HTTP 和 OTLP/gRPC 两种上报协议，可对接 Jaeger、Grafana Tempo、Datadog、阿里云 ARMS 等主流 Tracing 后端。所有服务间注入 Trace Context，实现端到端请求追踪。一个典型的对话请求 Trace 包含：JWT 认证 → RBAC 授权 → 查询改写 → 向量检索 → 全文检索 → RRF 融合 → Rerank → 上下文构建 → LLM 生成（Span 树覆盖每个子步骤的耗时和状态）。

### 7.3 指标采集（Prometheus）

核心指标包括：检索 Recall@K / MRR / 延迟、LLM 调用次数 / Token 用量 / 延迟、文档处理吞吐 / 成功率、HTTP QPS / 延迟 / 错误率、DB 连接池 / 向量存储大小 / MinIO 用量。

### 7.4 Grafana 预置面板

- **系统概览面板**：QPS、P50/P95/P99 延迟、错误率、在线用户数
- **RAG 质量面板**：检索 Recall@K 趋势、低置信度请求占比、引用准确率
- **LLM 用量面板**：各模型 Token 消耗、调用延迟分布、API 错误率
- **文档处理面板**：每小时处理量、成功率、平均处理时间、队列积压

### 7.5 关键告警规则

| 告警 | 条件 | 级别 |
|---|---|---|
| API 错误率过高 | `rate(5xx) > 1%` 持续 5min | Critical |
| LLM API 超时率过高 | `rate(timeout) > 5%` 持续 3min | Warning |
| 检索低置信度占比过高 | `rate(low_confidence) > 20%` 持续 15min | Warning |
| 数据库连接池耗尽 | `active > 80% max` | Critical |
| 向量存储不可达 | 连续 3 次 Health Check 失败 | Critical |

### 7.6 检索质量评估

内建离线评估（标注工具 + Recall@K / MRR / NDCG 计算）和在线反馈（👍/👎 + 反馈原因分类）双轨机制。反馈数据用于：识别低质量知识库、作为 Rerank 模型微调信号、触发自动重试对比。

---

## 八、数据模型设计

### 8.1 核心实体

```text
Organization (组织)
  ├── Member (成员) 1:N
  │     └── User (用户)
  ├── Team (团队) 1:N
  │     └── TeamMember (团队成员)
  │
  └── Resource (组织资源)
        ├── KnowledgeBase (知识库)
        │     ├── Document (文档) 1:N
        │     │     └── DocumentChunk (分块) 1:N
        │     └── ProcessingTask (处理任务) 1:N
        ├── Chat (对话) 1:N
        │     └── Message (消息) 1:N
        ├── WorkflowDefinition (工作流定义) 1:N
        │     └── WorkflowRun (工作流运行) 1:N
        │           └── WorkflowRunStep (步骤运行) 1:N
        ├── ApiKey (API 密钥) 1:N
        ├── LlmConfig (对话模型配置) 1:N
        ├── EmbeddingConfig (向量模型配置) 1:N
        └── UserPreference (用户偏好) 1:1
```

### 8.2 关键实体字段

**KnowledgeBase（知识库）。** `uuid`（对外标识）、`name`、`icon`、`color`、`org_id`（所属组织）、`owner_id`（资源所有者）、`visibility`（private/team/org/public）、`retrieval_strategy`（检索策略配置）。

**Document（文档）。** `file_name`、`file_type`、`file_size`、`content_modality`（text/image/video）、`minio_path`、`status`、`chunk_count`。

**DocumentChunk（文档分块）。** `content`（分块文本）、`title`（分块标题）、`tags`（分块标签）、`quality_score`（质量评分 0-100）、`embedding_id`（向量库 ID）、`embedding_model`（使用的模型标识）、`fts_vector`（PostgreSQL 全文索引向量）、`related_chunk_ids`（关联分块）。

**Message（消息）。** `role`（user/assistant）、`content`（支持 Markdown + 多模态引用）、`citations`（引用信息 JSON，含文本/图片/视频时间戳引用）、`retrieval_data`（检索过程数据）、`media_refs`（混合媒体引用列表）。

### 8.3 数据库迁移

使用 Alembic 管理 PostgreSQL 数据库 schema 的版本化迁移。应用启动时自动执行迁移，确保 schema 与代码版本一致。

---

## 九、安全设计

### 9.1 认证与授权

**JWT Token。** 用户登录后获得 HS256 签名的 JWT Token，包含 `sub`（用户 ID）、`org_id`（当前组织）、`roles`（角色列表）和 `exp`（过期时间）。

**双阶段授权。** 请求先经 JWT 认证中间件解析用户身份和组织上下文，再经 RBAC 授权中间件根据 `resource:action` 权限编码匹配角色权限。前端路由守卫和 `usePermission` hook 实现 UI 层的权限控制。

**API Key 隔离。** 服务端检索接口（`/openapi/*`）使用独立的 API Key 认证，支持速率限制和到期时间配置。

### 9.2 数据隔离

所有资源通过 `tenant_id` 行级安全策略严格隔离。API 层在查询时强制注入 `tenant_id` 过滤条件，防止跨租户越权访问。企业版支持可选的 PostgreSQL Schema 级隔离。

### 9.3 内容安全

系统集成内容安全审查模块，在对话的输入和输出两端进行自动审核。用户提问和模型回答均经过安全策略引擎检测，识别并拦截违规内容（涉政、色情、暴力、违法信息等），确保企业应用的内容合规性。审查策略支持按组织维度配置敏感词库和拦截级别，审查日志完整记录以供审计。

### 9.4 跨域与传输安全

CORS 策略在开发环境宽松，在生产环境严格。容器化部署时，建议在反向代理层（Nginx/Caddy）配置 HTTPS 终端。日志系统自动脱敏 API Key、JWT Token、用户邮箱等敏感字段。

---

## 十、前端设计

### 10.1 技术栈

| 类别 | 技术 | 说明 |
|---|---|---|
| 框架 | Next.js 16 (App Router) | React 18 服务端渲染 |
| 语言 | TypeScript | 类型安全 |
| 样式 | Tailwind CSS 4 + shadcn/ui | 原子化 CSS + 组件库 |
| 国际化 | next-intl | 中英文双语支持 |
| 流程图 | @xyflow/react (React Flow) | RAG 管道图和工作流编辑器 |
| Markdown | react-markdown + remark-gfm + rehype-highlight | 回答渲染 + 代码高亮 |
| 文件上传 | react-dropzone | 拖拽上传 |
| 多模态渲染 | Mermaid + react-syntax-highlighter + 原生 video/audio | 图表/代码/视频/音频渲染 |

### 10.2 页面路由

采用 Next.js App Router 的文件系统路由，语言前缀自动注入：

| 页面 | 路由路径 |
|---|---|
| 首页 | `/` |
| 登录 | `/[locale]/login` |
| 注册 | `/[locale]/register` |
| 控制台 | `/[locale]/dashboard` |
| 知识库列表 | `/[locale]/dashboard/knowledge` |
| 知识库详情 | `/[locale]/dashboard/knowledge/[id]` |
| 文档上传 | `/[locale]/dashboard/knowledge/[id]/upload` |
| 分块管理 | `/[locale]/dashboard/knowledge/[id]/chunks` |
| 对话列表 | `/[locale]/dashboard/chat` |
| 对话详情 | `/[locale]/dashboard/chat/[id]` |
| RAG 管道 | `/[locale]/dashboard/rag` |
| 对话模型配置 | `/[locale]/dashboard/llm-configs` |
| 向量模型配置 | `/[locale]/dashboard/embedding-configs` |
| API 密钥 | `/[locale]/dashboard/api-keys` |
| 工作流列表 | `/[locale]/dashboard/workflows` |
| 工作流编辑器 | `/[locale]/dashboard/workflows/[id]` |
| 组织管理 | `/[locale]/dashboard/organization` |
| 成员管理 | `/[locale]/dashboard/organization/members` |
| 环境自检 | `/[locale]/dashboard/health` |

### 10.3 组件分层架构

1. **UI 基础组件（components/ui/）**：基于 Radix UI 原语 + shadcn/ui，提供 Button、Dialog、Select、Tabs 等 50+ 基础组件
2. **业务组件**：chat/（对话渲染、引用预览、多模态展示）、knowledge-base/（知识库卡片、文档上传、分块编辑器）、workflow/（工作流编辑器、步骤节点）、organization/（成员管理、权限配置）
3. **骨架屏组件（components/skeletons/）**：为各页面提供加载态骨架屏
4. **布局组件（components/layout/）**：控制台侧边栏、面包屑、页面容器

### 10.4 流式解析层

前端实现了完整的 Vercel AI Data Stream 解析器，处理三种流事件：`type 0`（文本增量）、`type 2`（检索状态/引用/低置信度 JSON）和自定义事件（检索步骤进度、多模态媒体引用、Rerank 结果）。

---

## 十一、部署与开箱即用

### 11.1 部署方式

| 方式 | 命令 | 适用场景 | 启动时间 |
|---|---|---|---|
| 单机演示 | `docker compose up -d --build` | 本地开发、演示 | ~2min |
| 生产部署 | `docker compose -f docker-compose.prod.yml up -d --build` | VPS、服务器 | ~2min |
| 快速脚本 | `./deploy.sh` | rsync 到 VPS 并启动 | ~3min |
| 混合开发 | `docker compose up -d db minio` + `pnpm dev` | 本地开发 | ~30s |

### 11.2 零配置默认栈

系统自带完整的内建依赖，首次启动自动完成：数据库迁移（Alembic）→ MinIO Bucket 创建 → Chroma 客户端预热 → 模型连通性检测 → 可选示例知识库加载 → 健康检查就绪。

**完全离线模式。** 配置 `CHAT_PROVIDER=ollama` 并使用 `bge-m3` 作为 Embedding 模型后，无需任何外部 API Key 即可运行。

### 11.3 引导式上手

新用户首次登录后展示分步引导卡片（创建知识库 → 上传文档 → 配置模型 → 开始对话），支持跳过引导或查看完整教程。环境自检面板（`/dashboard/health`）实时显示 PostgreSQL/MinIO/Chroma/LLM/Embedding/磁盘空间六项服务的健康状态。

### 11.4 生产检查清单

1. 设置强随机 `SECRET_KEY`（≥ 32 字符）
2. 更换 PostgreSQL 和 MinIO 的默认凭据
3. 配置 `WEB_BASE_URL`、`API_BASE_URL`、`CORS_ALLOWED_ORIGINS` 为实际域名
4. 配置反向代理 HTTPS 和 SSE 支持（`proxy_buffering off`）
5. 定期备份 PostgreSQL、MinIO 和向量数据
6. 设置 `ENVIRONMENT=production` 启用严格 CORS
7. 部署 Prometheus + Grafana 可观测栈

### 11.5 资源建议

| 环境 | 内存 | 说明 |
|---|---|---|
| 最小 | 4GB | Ollama 本地模型可能不足 |
| 推荐 | 8GB+ | 支持本地 Ollama 和完整服务栈 |
| Docker Compose | 8GB+ | 6 个容器：API + Web + DB + Chroma + MinIO + Redis |

---

## 十二、扩展性设计

### 12.1 Provider 插件化

LLM、Embedding 和 Rerank Provider 均通过注册表模式（Registry Pattern）管理。新增 Provider 只需在注册表中注册、在工厂类中添加创建逻辑、在前端配置中添加 UI 元数据。

### 12.2 向量存储可替换

向量存储通过 `BaseVectorStore` 抽象基类定义接口，`ChromaVectorStore`、`QdrantVectorStore` 和 `MilvusVectorStore` 分别实现。切换向量存储只需修改 `VECTOR_STORE_TYPE` 环境变量。

### 12.3 工作流扩展

工作流引擎支持通过模板注册表添加预置模板，步骤执行器通过插件模式添加新的步骤类型。MCP 工具步骤使工作流能够编排任意外部工具。

### 12.4 格式解析器扩展

统一内容模型（`ParsedDocument` / `ParsedContent`）和格式感知分块引擎（`ChunkingStrategy`）使新增文件格式只需实现对应的 Loader 和 Chunking Strategy，对已有管线无侵入。

### 12.5 API 路由扩展

FastAPI 的路由通过 `APIRouter` 组织，新增功能模块只需创建新的路由文件并在 `api.py` 中 `include_router`。

---

## 十三、API 设计原则

**统一的检索入口。** 无论使用哪种检索策略（向量/全文/混合/Rerank），前端和外部调用方使用同一套检索 API，策略通过 `strategy` 参数切换，对调用方透明。

**渐进式增强。** 新功能以可选参数的形式加入现有 API，不破坏向后兼容性。

**流式与非流式双模式。** 所有耗时操作（检索、Rerank、工作流执行）同时支持 SSE 流式和 REST 非流式。

**多模态透传。** API 返回结构中预留 `media_refs` 和 `content_type` 字段，前端根据内容类型自动选择渲染组件。

**多租户上下文。** 所有 API 请求在认证层解析 `org_id` 上下文，RBAC 权限检查在请求进入路由处理前完成，对业务代码透明。

---

## 十四、实施路线图

| 阶段 | 内容 | 优先级 |
|---|---|---|
| **Phase 1** | 全文检索 (BM25 + PostgreSQL tsvector) + RRF 混合检索 | P0 |
| **Phase 2** | Chunk 级管理 API + 前端编辑面板 | P0 |
| **Phase 3** | 多租户架构：Organization + Member 模型、行级隔离 | P0 |
| **Phase 4** | RBAC：角色定义、权限中间件、前端权限控制 | P0 |
| **Phase 5** | 可观测：OpenTelemetry Tracing + Prometheus Metrics + Grafana | P1 |
| **Phase 6** | 格式扩展：XLSX、PPTX、CSV、HTML、JSON、XML、EPUB、RTF | P1 |
| **Phase 7** | Rerank 集成（BGE-Reranker 本地部署 + Cohere/Jina API） | P1 |
| **Phase 8** | 开箱即用：引导式上手、环境自检面板、示例知识库、Ollama 离线模式 | P1 |
| **Phase 9** | 图片理解管线（OCR + 视觉描述 + CLIP Embedding） | P2 |
| **Phase 10** | MCP 服务端实现（暴露 RAG 工具给外部客户端） | P2 |
| **Phase 11** | MCP 客户端实现（连接外部 MCP 工具 + 工作流集成） | P2 |
| **Phase 12** | 检索质量评估：标注工具 + 在线反馈闭环 | P2 |
| **Phase 13** | 视频解析管线 + 时序检索 | P3 |
| **Phase 14** | 图文混合回复 + 多模态前端渲染 | P3 |
| **Phase 15** | 代码感知分块 + SVG 格式支持 | P3 |

**关键技术依赖：** PostgreSQL `zhparser`（中文分词）、FlagEmbedding（BGE-Reranker）、OpenTelemetry SDK（Python/JS）、Prometheus client + Grafana、PaddleOCR + CLIP（图片理解）、FFmpeg + Whisper（视频解析）、MCP SDK（Python/TypeScript）、Marker + python-pptx + openpyxl + EbookLib（文档解析增强）。

---

## 十五、总结

TuringRAG 是一个面向企业级场景的 RAG 智能体平台，在设计上平衡了功能完整性与部署简便性，并在传统 RAG 之上融入了智能体的自主决策与工具编排能力。其核心设计特色包括：

**智能体原生。** 工作流引擎、MCP 工具集成和感知-决策-执行-反馈四层智能体架构，使 TuringRAG 从知识库问答系统升维为可自主执行复杂任务的智能体平台。

**多租户 + RBAC 就绪。** 三级租户模型和七种组织角色的权限体系，确保系统从单用户到大型企业均可安全部署。

**全链路可观测。** AI 质量层、应用层、基础设施层三层观测体系，结合分布式追踪和检索质量评估，使智能体的每一步决策都可审计、可调试、可优化。

**多模态 + 多策略检索。** 20+ 格式支持覆盖文档、图片、视频，向量/全文/混合/Rerank 四种检索策略按知识库独立配置。

**模型与存储无关。** 通过 Provider 抽象层和向量存储抽象层，不绑定任何特定厂商。

**开箱即用。** 完整的 Docker Compose 编排、内建默认栈和引导式上手流程，5 分钟从安装到首次问答。

**MCP 生态集成。** 作为 MCP 服务端暴露能力给外部 AI 客户端，作为 MCP 客户端连接外部工具扩展自身能力边界。

**持续演进。** 十五阶段实施路线图覆盖了从基础 RAG 到全格式知识智能体的完整进化路径。
