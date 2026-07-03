"use client";

import { useCallback, useEffect, useState } from "react";
import { useTranslations } from "next-intl";
import { Plus, Workflow } from "lucide-react";
import { toast } from "sonner";

import { DashboardPageContainer } from "@/components/layout/dashboard-page-container";
import { WorkflowCard } from "@/components/workflow/workflow-card";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { Spinner } from "@/components/ui/spinner";
import { Link, useRouter } from "@/i18n/navigation";
import { runWorkflowStream } from "@/lib/workflow-run-stream";
import {
  deleteWorkflow,
  listWorkflows,
  type WorkflowDefinition,
} from "@/lib/workflow";

export default function WorkflowsPage() {
  const t = useTranslations("dashboard.workflows");
  const router = useRouter();
  const [items, setItems] = useState<WorkflowDefinition[]>([]);
  const [loading, setLoading] = useState(true);
  const [runningId, setRunningId] = useState<string | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    try {
      setItems(await listWorkflows());
    } catch (e) {
      toast.error(e instanceof Error ? e.message : "Failed to load workflows");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  const handleRun = async (wf: WorkflowDefinition) => {
    setRunningId(wf.uuid);
    try {
      const runUuid = await runWorkflowStream({
        workflowUuid: wf.uuid,
        input: {},
        onEvent: () => {},
      });
      if (runUuid) {
        router.push(`/dashboard/workflows/runs/${runUuid}`);
      } else {
        toast.error(t("list.runNoId"));
      }
    } catch (e) {
      toast.error(e instanceof Error ? e.message : t("list.runFailed"));
    } finally {
      setRunningId(null);
    }
  };

  const handleDelete = async (uuid: string) => {
    try {
      await deleteWorkflow(uuid);
      setItems((prev) => prev.filter((x) => x.uuid !== uuid));
      toast.success(t("toolbar.deleted"));
    } catch (e) {
      toast.error(e instanceof Error ? e.message : t("list.deleteFailed"));
    }
  };

  return (
    <DashboardPageContainer>
      <div className="mb-6 flex items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight">{t("title")}</h1>
          <p className="mt-1 text-sm text-muted-foreground">{t("description")}</p>
        </div>
        <Button asChild>
          <Link href="/dashboard/workflows/new">
            <Plus className="size-4" />
            {t("new")}
          </Link>
        </Button>
      </div>

      {loading ? (
        <div className="flex justify-center py-16">
          <Spinner className="size-8" />
        </div>
      ) : items.length === 0 ? (
        <Card>
          <CardContent className="flex flex-col items-center gap-4 py-16 text-center">
            <Workflow className="size-10 text-muted-foreground" />
            <p className="text-muted-foreground">{t("empty")}</p>
            <Button asChild variant="outline">
              <Link href="/dashboard/workflows/new">{t("new")}</Link>
            </Button>
          </CardContent>
        </Card>
      ) : (
        <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
          {items.map((wf) => (
            <WorkflowCard
              key={wf.uuid}
              workflow={wf}
              running={runningId === wf.uuid}
              onRun={() => handleRun(wf)}
              onDelete={() => handleDelete(wf.uuid)}
            />
          ))}
        </div>
      )}
    </DashboardPageContainer>
  );
}
