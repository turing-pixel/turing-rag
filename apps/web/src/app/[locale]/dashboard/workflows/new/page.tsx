"use client";

import { useCallback, useEffect, useState } from "react";
import { useTranslations } from "next-intl";
import { useRouter } from "@/i18n/navigation";
import { toast } from "sonner";

import { DashboardPageContainer } from "@/components/layout/dashboard-page-container";
import { Spinner } from "@/components/ui/spinner";
import { WorkflowCreateView } from "@/components/workflow/workflow-create-view";
import { api } from "@/lib/api";
import {
  createWorkflow,
  listWorkflowTemplates,
  type WorkflowTemplate,
} from "@/lib/workflow";

interface KnowledgeBaseOption {
  uuid: string;
  name: string;
}

export default function NewWorkflowPage() {
  const t = useTranslations("dashboard.workflows");
  const router = useRouter();
  const [templates, setTemplates] = useState<WorkflowTemplate[]>([]);
  const [kbs, setKbs] = useState<KnowledgeBaseOption[]>([]);
  const [templateKey, setTemplateKey] = useState("");
  const [name, setName] = useState("");
  const [selectedKb, setSelectedKb] = useState<string[]>([]);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [llmConfigs, setLlmConfigs] = useState<
    Array<{ id: number; name: string; provider: string; model: string }>
  >([]);
  const [llmConfigId, setLlmConfigId] = useState("");

  useEffect(() => {
    (async () => {
      try {
        const [tpls, kbList, llmList] = await Promise.all([
          listWorkflowTemplates(),
          api.get("/api/knowledge-base") as Promise<KnowledgeBaseOption[]>,
          api.get("/api/llm-configs") as Promise<
            Array<{ id: number; name: string; provider: string; model: string }>
          >,
        ]);
        setTemplates(tpls);
        setKbs(kbList);
        setLlmConfigs(llmList);
        if (tpls[0]) {
          setTemplateKey(tpls[0].key);
          setName(tpls[0].name);
        }
      } catch (e) {
        toast.error(
          e instanceof Error ? e.message : t("runDetailPage.loadFailed")
        );
      } finally {
        setLoading(false);
      }
    })();
  }, [t]);

  const handleTemplateChange = useCallback(
    (key: string) => {
      const tpl = templates.find((x) => x.key === key);
      setTemplateKey(key);
      if (tpl && (!name || templates.some((x) => x.name === name))) {
        setName(tpl.name);
      }
    },
    [name, templates]
  );

  const toggleKb = useCallback((uuid: string) => {
    setSelectedKb((prev) =>
      prev.includes(uuid) ? prev.filter((id) => id !== uuid) : [...prev, uuid]
    );
  }, []);

  const handleCreate = useCallback(async () => {
    if (!templateKey || !name.trim()) return;
    setSaving(true);
    try {
      const wf = await createWorkflow({
        template_key: templateKey,
        name: name.trim(),
        config: { knowledge_base_uuids: selectedKb },
        llm_config_id: llmConfigId ? Number(llmConfigId) : undefined,
      });
      toast.success(t("created"));
      router.push(`/dashboard/workflows/${wf.uuid}`);
    } catch (e) {
      toast.error(e instanceof Error ? e.message : t("createFailed"));
    } finally {
      setSaving(false);
    }
  }, [llmConfigId, name, router, selectedKb, t, templateKey]);

  if (loading) {
    return (
      <DashboardPageContainer>
        <div className="flex justify-center py-16">
          <Spinner className="size-8" />
        </div>
      </DashboardPageContainer>
    );
  }

  return (
    <DashboardPageContainer>
      <WorkflowCreateView
        templates={templates}
        knowledgeBases={kbs}
        llmConfigs={llmConfigs}
        templateKey={templateKey}
        name={name}
        selectedKb={selectedKb}
        llmConfigId={llmConfigId}
        saving={saving}
        onTemplateChange={handleTemplateChange}
        onNameChange={setName}
        onLlmChange={setLlmConfigId}
        onToggleKb={toggleKb}
        onCancel={() => router.push("/dashboard/workflows")}
        onSubmit={handleCreate}
      />
    </DashboardPageContainer>
  );
}
