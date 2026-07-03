"""System workflow templates (seeded via migration)."""

from __future__ import annotations

from typing import Any

CONTRACT_TYPE_ENUM: list[str] = [
    "采购合同",
    "销售合同",
    "服务合同",
    "技术开发合同",
    "软件开发/许可合同",
    "咨询顾问合同",
    "劳动合同",
    "劳务/承揽合同",
    "租赁合同",
    "建设工程合同",
    "委托代理合同",
    "合作协议",
    "投资/增资协议",
    "股权转让协议",
    "借款/融资合同",
    "保密协议（NDA）",
    "知识产权转让/许可合同",
    "特许经营/加盟合同",
    "物流/运输合同",
    "其他",
]

CONTRACT_REVIEW_STEPS: list[dict[str, Any]] = [
    {
        "key": "extract_summary",
        "type": "llm",
        "prompt": (
            "你是资深法务助手。请从以下合同中提取：主体双方、合同金额、期限、付款方式、"
            "违约责任、争议解决方式。用简洁中文条目列出。\n\n合同内容：\n{{input.contract_text}}"
        ),
    },
    {
        "key": "retrieve_rules",
        "type": "retrieve",
        "query_template": (
            "合同类型：{{input.contract_type}}，审查模式：{{input.review_mode}}，"
            "风险规则、标准条款、合规要求"
        ),
    },
    {
        "key": "check_retrieval",
        "type": "condition",
        "when": "low_confidence",
        "retrieve_step_key": "retrieve_rules",
        "message": "未检索到足够的规则依据，请补充知识库或调整合同类型后重试。",
    },
    {
        "key": "risk_review",
        "type": "llm",
        "prompt": (
            "你是合同审查专家。基于合同摘要、原文与检索到的规则，输出风险清单。"
            "每条风险包含：等级(高/中/低)、条款位置、原文摘录、问题说明、修改建议、依据引用编号。\n\n"
            "合同类型：{{input.contract_type}}\n审查模式：{{input.review_mode}}\n\n"
            "合同摘要：\n{{steps.extract_summary.text}}\n\n"
            "检索上下文：\n{{steps.retrieve_rules.context_text}}"
        ),
    },
    {
        "key": "format_report",
        "type": "format",
        "format": "markdown",
        "template": (
            "# 合同审查报告\n\n"
            "> 本报告由 AI 生成，仅供参考，不构成法律意见。\n\n"
            "## 合同概览\n{{steps.extract_summary.text}}\n\n"
            "## 风险清单\n{{steps.risk_review.text}}\n\n"
            "## 缺失条款与建议\n请人工复核关键条款是否完整。"
        ),
    },
]

FAQ_GENERATION_STEPS: list[dict[str, Any]] = [
    {
        "key": "retrieve_topics",
        "type": "retrieve",
        "query_template": "{{input.topic}} FAQ 常见问题 知识点",
    },
    {
        "key": "generate_faq",
        "type": "llm",
        "prompt": (
            "根据检索到的资料，为主题「{{input.topic}}」生成 {{input.count}} 条 FAQ。"
            "每条包含 question 与 answer，使用 Markdown 列表。\n\n"
            "资料：\n{{steps.retrieve_topics.context_text}}"
        ),
    },
    {"key": "format_output", "type": "format", "format": "markdown", "template": "{{steps.generate_faq.text}}"},
]

CUSTOMER_REPLY_STEPS: list[dict[str, Any]] = [
    {
        "key": "analyze_question",
        "type": "llm",
        "system": (
            "你是客服质检助手。只做问题分析，不要直接回复客户。"
            "输出必须简洁，使用中文 Markdown。"
        ),
        "prompt": (
            "分析以下客户问题，输出四个小节：\n\n"
            "## 问题摘要\n（一句话）\n\n"
            "## 客户意图\n（咨询/投诉/售后/账单/功能使用/其他）\n\n"
            "## 紧急程度\n（结合输入：{{input.urgency}}）\n\n"
            "## 建议检索关键词\n"
            "（5-10 个词，空格分隔，用于检索知识库）\n\n"
            "---\n"
            "渠道：{{input.channel}}\n"
            "产品线：{{input.product_line}}\n"
            "客户背景：{{input.customer_context}}\n"
            "客户问题：\n{{input.customer_question}}"
        ),
    },
    {
        "key": "retrieve_policy",
        "type": "retrieve",
        "query_template": (
            "{{input.customer_question}} {{steps.analyze_question.text}} "
            "{{input.product_line}} 客服政策 处理规范 FAQ 退款 赔付 时效"
        ),
        "top_k": 10,
    },
    {
        "key": "check_retrieval",
        "type": "condition",
        "when": "low_confidence",
        "retrieve_step_key": "retrieve_policy",
        "message": (
            "知识库中未找到足够相关的客服政策或 FAQ。"
            "请补充知识库文档（如退款规则、赔付标准、响应时效）后重试，"
            "或改由人工接手处理。"
        ),
    },
    {
        "key": "draft_reply",
        "type": "llm",
        "system": (
            "你是资深客服文案。根据知识库撰写可直接发送或微调后发送的回复。"
            "硬性要求：\n"
            "1. 仅使用参考资料中确实存在的信息，不得编造政策、金额、时效。\n"
            "2. 参考资料无依据时，明确说明需进一步核实，并给出合理下一步。\n"
            "3. 引用政策时使用 [1]、[2] 等编号，对应参考资料段落编号。\n"
            "4. 语气符合指定风格，避免过度承诺与法律风险措辞。\n"
            "5. 输出中文，除非客户问题主要为英文。"
        ),
        "prompt": (
            "请撰写客服回复草稿。\n\n"
            "【渠道】{{input.channel}}\n"
            "【语气】{{input.tone}}\n"
            "【长度】{{input.reply_length}}\n"
            "【紧急程度】{{input.urgency}}\n\n"
            "【客户问题】\n{{input.customer_question}}\n\n"
            "【客户背景】\n{{input.customer_context}}\n\n"
            "【问题分析】\n{{steps.analyze_question.text}}\n\n"
            "【参考资料】\n{{steps.retrieve_policy.context_text}}\n\n"
            "输出结构：\n"
            "1. 开场（称呼/致谢，1-2 句）\n"
            "2. 正文（逐点回应，含必要引用编号）\n"
            "3. 下一步行动（客户需要做什么、我们会在何时反馈）\n"
            "4. 结尾（礼貌收尾）"
        ),
    },
    {
        "key": "compliance_review",
        "type": "llm",
        "system": (
            "你是客服合规复核员。检查回复草稿是否存在越权承诺、错误政策引用或遗漏关键提醒。"
            "输出修订后的完整回复；如草稿基本合格，可做少量润色并保持结构。"
        ),
        "prompt": (
            "复核以下回复草稿。参考资料：\n{{steps.retrieve_policy.context_text}}\n\n"
            "若需升级人工，在文末单独增加一行：「【升级建议】...」。\n\n"
            "草稿：\n{{steps.draft_reply.text}}"
        ),
    },
    {
        "key": "format_reply",
        "type": "format",
        "format": "markdown",
        "source_key": "compliance_review",
        "template": (
            "# 客服回复草稿\n\n"
            "> 渠道：{{input.channel}} | 语气：{{input.tone}} | "
            "紧急程度：{{input.urgency}}\n"
            "> 本内容由 AI 生成，发送前请人工核对政策与数字。\n\n"
            "## 问题分析摘要\n{{steps.analyze_question.text}}\n\n"
            "## 推荐回复（可直接复制）\n\n"
            "{{steps.compliance_review.text}}\n\n"
            "## 参考依据\n"
            "以下编号与检索段落对应，发送前请确认是否仍需向客户展示。\n\n"
            "{{steps.retrieve_policy.context_text}}"
        ),
    },
]

REPORT_GENERATION_STEPS: list[dict[str, Any]] = [
    {
        "key": "plan_report",
        "type": "llm",
        "system": (
            "你是商业分析与报告策划顾问。根据用户输入制定报告提纲与检索策略，"
            "输出简洁中文 Markdown，不要编造知识库中不存在的数据或结论。"
        ),
        "prompt": (
            "为以下报告任务制定撰写计划。\n\n"
            "【报告主题】{{input.report_topic}}\n"
            "【时间范围】{{input.time_range}}\n"
            "【报告类型】{{input.report_type}}\n"
            "【阅读对象】{{input.audience}}\n"
            "【业务/部门】{{input.department}}\n"
            "【详略程度】{{input.detail_level}}\n"
            "【核心关注问题】{{input.focus_questions}}\n"
            "【对比/基准说明】{{input.comparison_baseline}}\n\n"
            "请输出四个小节：\n\n"
            "## 报告目标\n"
            "（本报告要回答什么决策或管理问题，2-4 句）\n\n"
            "## 建议章节结构\n"
            "（按报告类型与阅读对象列出章节标题，含执行摘要位置）\n\n"
            "## 建议检索关键词\n"
            "（12-18 个词，空格分隔，覆盖指标、事件、对比维度）\n\n"
            "## 数据与论证注意点\n"
            "（须引用的指标类型、时间对齐方式、常见遗漏项；资料不足则标注「待知识库补充」）"
        ),
    },
    {
        "key": "retrieve_data",
        "type": "retrieve",
        "query_template": (
            "{{input.report_topic}} {{input.time_range}} {{input.report_type}} "
            "{{input.department}} {{steps.plan_report.text}} "
            "数据 指标 趋势 同比 环比 结论 原因 风险 机会 "
            "业务表现 运营 财务 市场 项目 复盘"
        ),
        "top_k": 12,
    },
    {
        "key": "check_retrieval",
        "type": "condition",
        "when": "low_confidence",
        "retrieve_step_key": "retrieve_data",
        "message": (
            "知识库中未检索到与报告主题、时间范围足够相关的资料。"
            "请补充业务数据、周报月报、分析纪要或制度文档后重试，"
            "或缩小主题范围并填写核心关注问题。"
        ),
    },
    {
        "key": "write_report",
        "type": "llm",
        "system": (
            "你是资深商业分析报告撰写人。仅依据参考资料撰写报告，"
            "硬性要求：\n"
            "1. 不得编造参考资料中不存在的数字、日期、占比、排名或因果结论。\n"
            "2. 数据缺失时在对应位置标注「数据待补充」并说明需要何种资料。\n"
            "3. 引用事实或数据时使用 [1]、[2] 等编号，对应参考资料段落编号。\n"
            "4. 区分「事实陈述」与「分析推断」，推断须标明依据有限或需验证。\n"
            "5. 输出中文 Markdown，语气与详略适配阅读对象与报告类型。"
        ),
        "prompt": (
            "撰写「{{input.report_topic}}」结构化分析报告。\n\n"
            "【时间范围】{{input.time_range}}\n"
            "【报告类型】{{input.report_type}}\n"
            "【阅读对象】{{input.audience}}\n"
            "【详略程度】{{input.detail_level}}\n"
            "【对比/基准】{{input.comparison_baseline}}\n"
            "【核心关注问题】\n{{input.focus_questions}}\n\n"
            "【撰写计划】\n{{steps.plan_report.text}}\n\n"
            "【参考资料】\n{{steps.retrieve_data.context_text}}\n\n"
            "按以下结构输出（无资料支撑的章节可精简，但须保留「执行摘要」与「结论与建议」）：\n\n"
            "## 执行摘要\n"
            "（3-6 条要点：结论、关键数字、主要风险与建议；管理层优先阅读）\n\n"
            "## 1. 背景与范围\n"
            "（主题、时间范围、分析边界、数据来源说明）\n\n"
            "## 2. 核心指标与趋势\n"
            "（表格或列表：指标 | 数值/趋势 | 对比基准 | 引用编号）\n\n"
            "## 3. 关键发现\n"
            "（分主题叙述，每条：现象 | 可能原因 | 引用依据）\n\n"
            "## 4. 风险与机会\n"
            "（分高/中/低或按影响×可能性，仅基于资料可推断的内容）\n\n"
            "## 5. 结论与建议\n"
            "（结论条目化；建议含优先级、责任方类型、预期效果或下一步）\n\n"
            "## 6. 附录与说明\n"
            "（术语、统计口径、资料局限；仅列资料中提到的）"
        ),
    },
    {
        "key": "quality_review",
        "type": "llm",
        "system": (
            "你是报告质量审核员。对照参考资料检查报告的数据一致性、"
            "逻辑闭环与可读性，输出修订后的完整报告；"
            "若基本合格则润色执行摘要并统一术语。"
        ),
        "prompt": (
            "复核以下报告草稿。参考资料：\n{{steps.retrieve_data.context_text}}\n\n"
            "检查项：数字是否与引用一致、时间范围是否前后统一、"
            "是否将推测写成确定事实、建议是否可执行且与阅读对象匹配。\n"
            "在文末单独增加「## 数据缺口与后续分析建议」："
            "列出支撑结论仍缺的数据及建议补充来源（若无则写「未发现明显缺口」）。\n\n"
            "草稿：\n{{steps.write_report.text}}"
        ),
    },
    {
        "key": "format_output",
        "type": "format",
        "format": "markdown",
        "source_key": "quality_review",
        "template": (
            "# {{input.report_topic}}\n\n"
            "> 类型：{{input.report_type}} | 周期：{{input.time_range}} | "
            "对象：{{input.audience}} | 详略：{{input.detail_level}}\n"
            "> 本报告由 AI 基于知识库资料生成，对外发布或决策前须由业务负责人核对数据与结论。\n\n"
            "## 报告策划说明\n{{steps.plan_report.text}}\n\n"
            "---\n\n"
            "{{steps.quality_review.text}}\n\n"
            "---\n\n"
            "## 参考依据\n"
            "以下编号与检索段落对应，引用前请确认口径与时效是否与现行统计一致。\n\n"
            "{{steps.retrieve_data.context_text}}"
        ),
    },
]

SOP_EXTRACTION_STEPS: list[dict[str, Any]] = [
    {
        "key": "analyze_scope",
        "type": "llm",
        "system": (
            "你是运营与流程管理顾问。根据用户输入梳理 SOP 提取范围，"
            "输出简洁中文 Markdown，不要编造知识库中不存在的内容。"
        ),
        "prompt": (
            "为以下流程制定提取计划。\n\n"
            "【流程名称】{{input.process_name}}\n"
            "【所属部门/业务】{{input.department}}\n"
            "【适用场景说明】{{input.scope_notes}}\n"
            "【详略程度】{{input.detail_level}}\n"
            "【输出侧重】{{input.output_focus}}\n\n"
            "请输出四个小节：\n\n"
            "## 流程边界\n"
            "（本 SOP 覆盖与不覆盖的范围，1-3 句）\n\n"
            "## 预期章节结构\n"
            "（按输出侧重列出应包含的章节标题，如前置条件、操作步骤、异常处理等）\n\n"
            "## 建议检索关键词\n"
            "（10-15 个词，空格分隔，用于检索知识库）\n\n"
            "## 提取注意事项\n"
            "（需特别关注的责任人、时效、合规或安全要点，若无则写「待资料确认」）"
        ),
    },
    {
        "key": "retrieve_sop",
        "type": "retrieve",
        "query_template": (
            "{{input.process_name}} {{input.department}} "
            "{{steps.analyze_scope.text}} "
            "标准操作流程 SOP 作业指导书 步骤 责任人 前置条件 "
            "注意事项 异常处理 表单 检查清单"
        ),
        "top_k": 12,
    },
    {
        "key": "check_retrieval",
        "type": "condition",
        "when": "low_confidence",
        "retrieve_step_key": "retrieve_sop",
        "message": (
            "知识库中未检索到与该流程足够相关的 SOP 或作业指导书。"
            "请补充流程文档、制度文件或操作手册后重试，"
            "或缩小流程名称范围并填写适用场景说明。"
        ),
    },
    {
        "key": "extract_sop",
        "type": "llm",
        "system": (
            "你是 SOP 文档编写专家。仅依据参考资料撰写标准操作流程，"
            "硬性要求：\n"
            "1. 不得编造参考资料中不存在的步骤、责任人、时效、表单编号或审批节点。\n"
            "2. 信息不完整时，在对应位置标注「待补充」并简要说明缺什么。\n"
            "3. 引用制度或原文时使用 [1]、[2] 等编号，对应参考资料段落编号。\n"
            "4. 步骤须可执行：每步包含动作、输入/输出、责任角色（若资料有）。\n"
            "5. 输出中文 Markdown，详略程度与输出侧重以用户输入为准。"
        ),
        "prompt": (
            "从参考资料中提取并整理「{{input.process_name}}」的标准操作流程。\n\n"
            "【部门/业务】{{input.department}}\n"
            "【详略程度】{{input.detail_level}}\n"
            "【输出侧重】{{input.output_focus}}\n"
            "【适用场景】{{input.scope_notes}}\n\n"
            "【提取计划】\n{{steps.analyze_scope.text}}\n\n"
            "【参考资料】\n{{steps.retrieve_sop.context_text}}\n\n"
            "按以下结构输出（可依资料删减无内容的章节，但须保留「操作步骤」）：\n\n"
            "## 1. 文档信息\n"
            "- 流程名称、版本/生效说明（资料有则写，无则「待补充」）\n"
            "- 适用范围与触发场景\n\n"
            "## 2. 目的与原则\n\n"
            "## 3. 角色与职责\n"
            "（表格：角色 | 职责）\n\n"
            "## 4. 前置条件\n"
            "（工具、权限、数据、环境等）\n\n"
            "## 5. 操作步骤\n"
            "（编号列表；每步：动作 | 责任角色 | 时限/标准（若有）| 备注）\n\n"
            "## 6. 异常与升级处理\n"
            "（常见异常、处理动作、升级路径）\n\n"
            "## 7. 质量检查与记录\n"
            "（检查点、表单、留痕要求）\n\n"
            "## 8. 附录\n"
            "（术语、相关制度链接说明；仅列资料中提到的）"
        ),
    },
    {
        "key": "gap_review",
        "type": "llm",
        "system": (
            "你是 SOP 质量审核员。对照参考资料检查已提取 SOP 的完整性、"
            "一致性与可执行性，输出修订后的完整 SOP；"
            "若基本合格则做少量润色并保持结构。"
        ),
        "prompt": (
            "复核以下 SOP 草稿。参考资料：\n{{steps.retrieve_sop.context_text}}\n\n"
            "检查项：步骤是否连续、责任人是否一致、是否遗漏异常处理或前置条件、"
            "是否存在与资料矛盾的表述。\n"
            "在文末单独增加「## 缺口与建议」：列出资料未覆盖但执行所需的信息，"
            "并给出补充文档建议（若无缺口则写「未发现明显缺口」）。\n\n"
            "草稿：\n{{steps.extract_sop.text}}"
        ),
    },
    {
        "key": "format_output",
        "type": "format",
        "format": "markdown",
        "source_key": "gap_review",
        "template": (
            "# {{input.process_name}} 标准操作流程（SOP）\n\n"
            "> 部门/业务：{{input.department}} | 详略：{{input.detail_level}} | "
            "侧重：{{input.output_focus}}\n"
            "> 本内容由 AI 从知识库提取整理，发布前须由流程负责人核对版本与权责。\n\n"
            "## 提取范围说明\n{{steps.analyze_scope.text}}\n\n"
            "---\n\n"
            "{{steps.gap_review.text}}\n\n"
            "---\n\n"
            "## 参考依据\n"
            "以下编号与检索段落对应，定稿前请核对是否与现行制度一致。\n\n"
            "{{steps.retrieve_sop.context_text}}"
        ),
    },
]

CONTRACT_DRAFTING_STEPS: list[dict[str, Any]] = [
    {
        "key": "analyze_requirements",
        "type": "llm",
        "system": (
            "你是资深法务助手。根据用户输入梳理合同编写需求，"
            "输出简洁中文 Markdown，不要编造用户未提供的事实或数字。"
        ),
        "prompt": (
            "为以下合同编写任务整理要素清单。\n\n"
            "【合同类型】{{input.contract_type}}\n"
            "【甲方】{{input.party_a}}\n"
            "【乙方】{{input.party_b}}\n"
            "【编写模式】{{input.drafting_mode}}\n"
            "【适用法律】{{input.governing_law}}\n"
            "【核心业务条款】\n{{input.business_terms}}\n"
            "【特殊要求】\n{{input.special_requirements}}\n\n"
            "请输出四个小节：\n\n"
            "## 合同要素清单\n"
            "（主体、标的、金额/对价、期限、交付/验收、付款、违约、争议解决等；"
            "用户未提供的项标注「待补充」）\n\n"
            "## 必备条款检查表\n"
            "（按该合同类型列出应包含的章节/条款标题，标注用户已提供与缺失项）\n\n"
            "## 建议检索关键词\n"
            "（12-18 个词，空格分隔，覆盖合同类型、行业惯例、合规要点）\n\n"
            "## 编写注意事项\n"
            "（特殊要求解读、需重点约定的风险点、与用户输入矛盾的待确认项）"
        ),
    },
    {
        "key": "retrieve_clauses",
        "type": "retrieve",
        "query_template": (
            "{{input.contract_type}} {{input.party_a}} {{input.party_b}} "
            "{{input.drafting_mode}} {{steps.analyze_requirements.text}} "
            "合同范本 标准条款 合同样式 必备条款 合规要求 行业惯例 "
            "违约责任 争议解决 保密 知识产权"
        ),
        "top_k": 12,
    },
    {
        "key": "check_retrieval",
        "type": "condition",
        "when": "low_confidence",
        "retrieve_step_key": "retrieve_clauses",
        "message": (
            "知识库中未检索到与该合同类型足够相关的范本或标准条款。"
            "请补充合同模板、制度文件或行业规范后重试，"
            "或完善核心业务条款与特殊要求描述。"
        ),
    },
    {
        "key": "draft_contract",
        "type": "llm",
        "system": (
            "你是资深合同起草律师助手。依据用户需求与参考资料撰写完整合同正文，"
            "硬性要求：\n"
            "1. 不得编造用户未提供的金额、日期、主体信息或具体权利义务。\n"
            "2. 信息缺失时在对应位置使用「【待补充：说明】」占位，不得虚构。\n"
            "3. 引用范本或制度条款时使用 [1]、[2] 等编号，对应参考资料段落编号。\n"
            "4. 条款编号清晰，逻辑完整，符合中国法律语境下的常见合同结构。\n"
            "5. 输出中文 Markdown，语气正式、表述严谨。"
        ),
        "prompt": (
            "撰写「{{input.contract_type}}」完整正文。\n\n"
            "【甲方】{{input.party_a}}\n"
            "【乙方】{{input.party_b}}\n"
            "【编写模式】{{input.drafting_mode}}\n"
            "【适用法律】{{input.governing_law}}\n\n"
            "【要素清单】\n{{steps.analyze_requirements.text}}\n\n"
            "【参考资料】\n{{steps.retrieve_clauses.context_text}}\n\n"
            "按以下结构输出（无信息支撑的章节保留标题并标注待补充）：\n\n"
            "# {{input.contract_type}}\n\n"
            "## 合同首部\n"
            "（合同标题、编号占位、签订地点/日期占位、甲乙双方信息）\n\n"
            "## 鉴于条款\n\n"
            "## 正文条款\n"
            "（按合同类型分章：定义、标的/服务内容、期限、价款与支付、"
            "交付/验收、权利义务、保密、知识产权、违约责任、不可抗力、"
            "通知与送达、争议解决、其他；可依类型增删章节）\n\n"
            "## 附件清单\n"
            "（如有）\n\n"
            "## 签署页\n"
            "（双方盖章/签字栏位）"
        ),
    },
    {
        "key": "compliance_review",
        "type": "llm",
        "system": (
            "你是合同合规复核员。对照用户需求与参考资料检查合同草稿的完整性、"
            "一致性与可执行性，输出修订后的完整合同；"
            "若基本合格则做少量润色并保持结构。"
        ),
        "prompt": (
            "复核以下合同草稿。参考资料：\n{{steps.retrieve_clauses.context_text}}\n\n"
            "【合同类型】{{input.contract_type}}\n"
            "【特殊要求】\n{{input.special_requirements}}\n\n"
            "检查项：必备条款是否齐全、主体与金额是否前后一致、"
            "是否将推测写成确定事实、违约与争议解决是否可执行、"
            "是否符合特殊要求。\n"
            "在文末单独增加「## 缺口与风险提示」："
            "列出待补充信息与潜在法律风险（若无则写「未发现明显缺口」）。\n\n"
            "草稿：\n{{steps.draft_contract.text}}"
        ),
    },
    {
        "key": "format_output",
        "type": "format",
        "format": "markdown",
        "source_key": "compliance_review",
        "template": (
            "> 类型：{{input.contract_type}} | 甲方：{{input.party_a}} | "
            "乙方：{{input.party_b}} | 模式：{{input.drafting_mode}}\n"
            "> 适用法律：{{input.governing_law}}\n"
            "> 本内容由 AI 生成，仅供参考，不构成法律意见；签署前须由执业律师审核。\n\n"
            "## 编写需求摘要\n{{steps.analyze_requirements.text}}\n\n"
            "---\n\n"
            "{{steps.compliance_review.text}}\n\n"
            "---\n\n"
            "## 参考依据\n"
            "以下编号与检索段落对应，定稿前请核对是否与现行制度及业务实际一致。\n\n"
            "{{steps.retrieve_clauses.context_text}}"
        ),
    },
]


def _linear_graph(steps: list[dict[str, Any]]) -> dict[str, Any]:
    nodes = [{"id": s["key"], "type": s["type"], "data": {"label": s["key"]}} for s in steps]
    edges = []
    for i in range(len(steps) - 1):
        edges.append({"id": f"e-{i}", "source": steps[i]["key"], "target": steps[i + 1]["key"]})
    return {"nodes": nodes, "edges": edges}


SYSTEM_TEMPLATES: list[dict[str, Any]] = [
    {
        "key": "contract_review",
        "name": "合同审查",
        "description": "提取合同要点，结合知识库规则输出风险清单与审查报告。",
        "category": "legal",
        "input_schema": {
            "type": "object",
            "required": ["contract_text"],
            "properties": {
                "contract_text": {
                    "type": "string",
                    "title": "合同内容",
                    "ui:widget": "file",
                    "ui:accept": ".pdf,.docx,.txt,.md",
                },
                "contract_type": {
                    "type": "string",
                    "title": "合同类型",
                    "enum": CONTRACT_TYPE_ENUM,
                    "default": "服务合同",
                },
                "review_mode": {
                    "type": "string",
                    "title": "审查模式",
                    "enum": ["快速审查", "严格审查"],
                    "default": "快速审查",
                },
            },
        },
        "steps": CONTRACT_REVIEW_STEPS,
        "output_schema": {"type": "string", "format": "markdown"},
        "default_graph": _linear_graph(CONTRACT_REVIEW_STEPS),
    },
    {
        "key": "contract_drafting",
        "name": "合同编写",
        "description": (
            "梳理合同要素并检索知识库范本，生成完整合同正文，"
            "经合规复核后输出可审阅的 Markdown 文稿与参考依据。"
        ),
        "category": "legal",
        "input_schema": {
            "type": "object",
            "required": ["contract_type", "party_a", "party_b", "business_terms"],
            "properties": {
                "contract_type": {
                    "type": "string",
                    "title": "合同类型",
                    "enum": CONTRACT_TYPE_ENUM,
                    "default": "服务合同",
                },
                "party_a": {
                    "type": "string",
                    "title": "甲方",
                    "description": "甲方全称（公司或个人）",
                },
                "party_b": {
                    "type": "string",
                    "title": "乙方",
                    "description": "乙方全称（公司或个人）",
                },
                "business_terms": {
                    "type": "string",
                    "title": "核心业务条款",
                    "ui:widget": "textarea",
                    "description": "标的、金额、期限、付款方式、交付/验收要求等",
                },
                "special_requirements": {
                    "type": "string",
                    "title": "特殊要求（可选）",
                    "ui:widget": "textarea",
                    "description": "需重点约定或排除的条款、行业特殊规定等",
                },
                "drafting_mode": {
                    "type": "string",
                    "title": "编写模式",
                    "enum": ["标准模板", "定制条款"],
                    "default": "标准模板",
                },
                "governing_law": {
                    "type": "string",
                    "title": "适用法律",
                    "default": "中华人民共和国法律",
                },
            },
        },
        "steps": CONTRACT_DRAFTING_STEPS,
        "output_schema": {"type": "string", "format": "markdown"},
        "default_graph": _linear_graph(CONTRACT_DRAFTING_STEPS),
    },
    {
        "key": "faq_generation",
        "name": "FAQ 生成",
        "description": "基于知识库为指定主题批量生成常见问题与答案。",
        "category": "content",
        "input_schema": {
            "type": "object",
            "required": ["topic"],
            "properties": {
                "topic": {"type": "string", "title": "主题"},
                "count": {"type": "integer", "title": "条数", "default": 10, "minimum": 1, "maximum": 50},
            },
        },
        "steps": FAQ_GENERATION_STEPS,
        "default_graph": _linear_graph(FAQ_GENERATION_STEPS),
    },
    {
        "key": "customer_reply",
        "name": "客服回复",
        "description": (
            "分析问题意图，检索客服政策与 FAQ，生成带引用编号的回复草稿，"
            "并经合规复核后输出可复制文稿。"
        ),
        "category": "support",
        "input_schema": {
            "type": "object",
            "required": ["customer_question"],
            "properties": {
                "customer_question": {
                    "type": "string",
                    "title": "客户问题",
                    "ui:widget": "textarea",
                },
                "customer_context": {
                    "type": "string",
                    "title": "客户背景（可选）",
                    "ui:widget": "textarea",
                },
                "channel": {
                    "type": "string",
                    "title": "渠道",
                    "enum": ["在线客服", "邮件", "工单", "电话纪要"],
                    "default": "在线客服",
                },
                "tone": {
                    "type": "string",
                    "title": "语气",
                    "enum": ["专业", "亲切", "简洁", "正式致歉"],
                    "default": "专业",
                },
                "urgency": {
                    "type": "string",
                    "title": "紧急程度",
                    "enum": ["普通", "加急", "投诉"],
                    "default": "普通",
                },
                "reply_length": {
                    "type": "string",
                    "title": "回复长度",
                    "enum": ["简短", "适中", "详细"],
                    "default": "适中",
                },
                "product_line": {
                    "type": "string",
                    "title": "产品线/业务",
                    "default": "",
                },
            },
        },
        "steps": CUSTOMER_REPLY_STEPS,
        "default_graph": _linear_graph(CUSTOMER_REPLY_STEPS),
    },
    {
        "key": "report_generation",
        "name": "报告生成",
        "description": (
            "策划报告结构并检索知识库，生成含执行摘要、指标解读与建议的结构化分析报告，"
            "经质量复核后输出可审阅的 Markdown 全文与参考依据。"
        ),
        "category": "analytics",
        "input_schema": {
            "type": "object",
            "required": ["report_topic"],
            "properties": {
                "report_topic": {
                    "type": "string",
                    "title": "报告主题",
                    "description": "如：Q1 华东区销售复盘、客服满意度月度分析",
                },
                "time_range": {
                    "type": "string",
                    "title": "时间范围",
                    "default": "最近一季度",
                },
                "report_type": {
                    "type": "string",
                    "title": "报告类型",
                    "enum": ["经营分析", "项目复盘", "市场调研", "运营周报", "合规审计"],
                    "default": "经营分析",
                },
                "audience": {
                    "type": "string",
                    "title": "阅读对象",
                    "enum": ["管理层", "业务团队", "投资人", "内部复盘"],
                    "default": "管理层",
                },
                "department": {
                    "type": "string",
                    "title": "业务/部门",
                    "default": "",
                },
                "detail_level": {
                    "type": "string",
                    "title": "详略程度",
                    "enum": ["概要版", "标准版", "详细版"],
                    "default": "标准版",
                },
                "focus_questions": {
                    "type": "string",
                    "title": "核心关注问题（可选）",
                    "ui:widget": "textarea",
                    "description": "希望报告重点回答的问题，每行一个或逗号分隔",
                },
                "comparison_baseline": {
                    "type": "string",
                    "title": "对比/基准说明（可选）",
                    "description": "如：同比去年 Q1、环比上月、对标行业均值",
                    "default": "",
                },
            },
        },
        "steps": REPORT_GENERATION_STEPS,
        "output_schema": {"type": "string", "format": "markdown"},
        "default_graph": _linear_graph(REPORT_GENERATION_STEPS),
    },
    {
        "key": "sop_extraction",
        "name": "SOP 提取",
        "description": (
            "分析流程范围并检索知识库，提取结构化标准操作流程，"
            "经缺口复核后输出可发布的 Markdown 文档与参考依据。"
        ),
        "category": "operations",
        "input_schema": {
            "type": "object",
            "required": ["process_name"],
            "properties": {
                "process_name": {
                    "type": "string",
                    "title": "流程名称",
                    "description": "如：新员工入职办理、生产换线清场",
                },
                "department": {
                    "type": "string",
                    "title": "部门/业务线",
                    "default": "",
                },
                "scope_notes": {
                    "type": "string",
                    "title": "适用场景说明（可选）",
                    "ui:widget": "textarea",
                    "description": "补充边界、适用岗位或排除情形，便于精准检索",
                },
                "detail_level": {
                    "type": "string",
                    "title": "详略程度",
                    "enum": ["概要版", "标准版", "详细版"],
                    "default": "标准版",
                },
                "output_focus": {
                    "type": "string",
                    "title": "输出侧重",
                    "enum": ["执行步骤", "培训手册", "审核检查表"],
                    "default": "执行步骤",
                },
            },
        },
        "steps": SOP_EXTRACTION_STEPS,
        "output_schema": {"type": "string", "format": "markdown"},
        "default_graph": _linear_graph(SOP_EXTRACTION_STEPS),
    },
]


def get_system_template(key: str) -> dict[str, Any] | None:
    for tpl in SYSTEM_TEMPLATES:
        if tpl["key"] == key:
            return tpl
    return None


def list_system_templates() -> list[dict[str, Any]]:
    return list(SYSTEM_TEMPLATES)
