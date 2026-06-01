"use client";

import { useEffect, useState } from "react";
import { useTranslations } from "next-intl";
import { toast } from "sonner";

import {
  WorkflowRunsPanel,
  type WorkflowRunListItem,
} from "@/components/workflow/workflow-runs-panel";
import {
  Sheet,
  SheetContent,
} from "@/components/ui/sheet";
import { Spinner } from "@/components/ui/spinner";
import { listWorkflowRuns } from "@/lib/workflow";

export type WorkflowRunSummary = WorkflowRunListItem;

export interface WorkflowRunsSheetProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  workflowUuid: string;
  workflowName?: string;
  /** When provided, skips fetch (e.g. workflow studio already loaded runs). */
  runs?: WorkflowRunSummary[];
}

export function WorkflowRunsSheet({
  open,
  onOpenChange,
  workflowUuid,
  runs: runsProp,
}: WorkflowRunsSheetProps) {
  const t = useTranslations("dashboard.workflows");
  const [runs, setRuns] = useState<WorkflowRunSummary[]>(runsProp ?? []);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    if (runsProp !== undefined) {
      setRuns(runsProp);
    }
  }, [runsProp]);

  useEffect(() => {
    if (!open || runsProp !== undefined) {
      return;
    }
    let cancelled = false;
    setLoading(true);
    listWorkflowRuns(workflowUuid)
      .then((data) => {
        if (!cancelled) {
          setRuns(data);
        }
      })
      .catch((e) => {
        if (!cancelled) {
          toast.error(e instanceof Error ? e.message : t("list.runsLoadFailed"));
        }
      })
      .finally(() => {
        if (!cancelled) {
          setLoading(false);
        }
      });
    return () => {
      cancelled = true;
    };
  }, [open, workflowUuid, runsProp, t]);

  return (
    <Sheet open={open} onOpenChange={onOpenChange}>
      <SheetContent showCloseButton={false} className="flex flex-col p-0 sm:max-w-md">
        {loading ? (
          <div className="flex flex-1 items-center justify-center py-8">
            <Spinner className="size-6" />
          </div>
        ) : (
          <WorkflowRunsPanel runs={runs} onClose={() => onOpenChange(false)} />
        )}
      </SheetContent>
    </Sheet>
  );
}
