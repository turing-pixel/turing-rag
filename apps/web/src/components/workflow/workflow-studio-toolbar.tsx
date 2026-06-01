"use client";

import { useState } from "react";
import { useTranslations } from "next-intl";
import {
  ArrowLeft,
  CalendarClock,
  FlaskConical,
  History,
  MoreHorizontal,
  Play,
  Plus,
  RotateCcw,
  Save,
  Trash2,
  Webhook,
} from "lucide-react";

import type { WorkflowStudioPanelMode } from "@/components/workflow/workflow-run-dock";
import type { WorkflowRunListItem } from "@/components/workflow/workflow-runs-panel";
import {
  AlertDialog,
  AlertDialogAction,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
} from "@/components/ui/alert-dialog";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { Spinner } from "@/components/ui/spinner";
import { Link } from "@/i18n/navigation";
import type { WorkflowSchedule, WorkflowWebhook } from "@/lib/workflow";
import { cn } from "@/lib/utils";

export interface LlmConfigOption {
  id: number;
  name: string;
  provider: string;
  model: string;
}

export type { WorkflowRunListItem };

export interface WorkflowStudioToolbarProps {
  workflowName: string;
  templateKey: string;
  lastRunStatus?: string | null;
  llmConfigId: string;
  llmConfigs: LlmConfigOption[];
  onLlmConfigChange: (id: string) => void;
  saving?: boolean;
  running?: boolean;
  onSave: () => void | Promise<void>;
  onResetTemplate: () => void | Promise<void>;
  onDelete: () => void | Promise<void>;
  onProductionRun: () => void | Promise<void>;
  runs: WorkflowRunListItem[];
  webhooks: WorkflowWebhook[];
  schedules: WorkflowSchedule[];
  webhookUrl: string;
  onWebhookUrlChange: (url: string) => void;
  cronExpr: string;
  onCronExprChange: (expr: string) => void;
  onAddWebhook: () => void | Promise<void>;
  onAddSchedule: () => void | Promise<void>;
  onAddStep: () => void;
  panelMode?: WorkflowStudioPanelMode | null;
  onTogglePanel?: (mode: WorkflowStudioPanelMode) => void;
  className?: string;
}

export function WorkflowStudioToolbar({
  workflowName,
  lastRunStatus,
  llmConfigId,
  llmConfigs,
  onLlmConfigChange,
  saving,
  running,
  onSave,
  onResetTemplate,
  onDelete,
  onAddStep,
  panelMode,
  onTogglePanel,
  className,
}: WorkflowStudioToolbarProps) {
  const t = useTranslations("dashboard.workflows");
  const [deleteOpen, setDeleteOpen] = useState(false);

  return (
    <>
      <header
        className={cn(
          "flex h-11 shrink-0 items-center gap-2 bg-background px-2 sm:px-3",
          className
        )}
      >
        <Button variant="ghost" size="icon-sm" asChild>
          <Link href="/dashboard/workflows" aria-label={t("title")}>
            <ArrowLeft />
          </Link>
        </Button>

        <div className="flex min-w-0 flex-1 items-center gap-2">
          <h1 className="truncate text-sm font-medium">{workflowName}</h1>
          {lastRunStatus ? <Badge variant="outline">{lastRunStatus}</Badge> : null}
        </div>

        <Select value={llmConfigId || "default"} onValueChange={onLlmConfigChange}>
          <SelectTrigger size="sm">
            <SelectValue placeholder={t("toolbar.llm")} />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value="default">{t("toolbar.llmDefault")}</SelectItem>
            {llmConfigs.map((c) => (
              <SelectItem key={c.id} value={String(c.id)}>
                {c.name}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>

        <Button variant="outline" size="sm" onClick={onSave} disabled={saving}>
          {saving ? <Spinner /> : <Save />}
          {t("save")}
        </Button>

        <Button
          variant={panelMode === "test" ? "secondary" : "outline"}
          size="sm"
          onClick={() => onTogglePanel?.("test")}
        >
          <FlaskConical />
          {t("studio.test")}
        </Button>

        <Button
          variant={panelMode === "run" ? "default" : "outline"}
          size="sm"
          onClick={() => onTogglePanel?.("run")}
          disabled={running && panelMode !== "run"}
        >
          {running && panelMode === "run" ? <Spinner /> : <Play />}
          {t("run")}
        </Button>

        <DropdownMenu>
          <DropdownMenuTrigger asChild>
            <Button
              variant={
                panelMode === "runs" || panelMode === "automation" ? "secondary" : "outline"
              }
              size="icon-sm"
            >
              <MoreHorizontal />
              <span className="sr-only">{t("toolbar.more")}</span>
            </Button>
          </DropdownMenuTrigger>
          <DropdownMenuContent
            align="end"
            className="min-w-52 w-56 **:data-[slot=dropdown-menu-item]:min-h-9 **:data-[slot=dropdown-menu-item]:px-3"
          >
            <DropdownMenuItem onClick={onAddStep}>
              <Plus />
              {t("studio.addStep")}
            </DropdownMenuItem>
            <DropdownMenuItem
              onClick={() => onTogglePanel?.("runs")}
              className={cn(panelMode === "runs" && "bg-accent")}
            >
              <History />
              {t("runs")}
            </DropdownMenuItem>
            <DropdownMenuItem
              onClick={() => onTogglePanel?.("automation")}
              className={cn(panelMode === "automation" && "bg-accent")}
            >
              <Webhook />
              {t("toolbar.automation")}
            </DropdownMenuItem>
            <DropdownMenuSeparator />
            <DropdownMenuItem onClick={onResetTemplate}>
              <RotateCcw />
              {t("resetTemplate")}
            </DropdownMenuItem>
            <DropdownMenuItem variant="destructive" onClick={() => setDeleteOpen(true)}>
              <Trash2 />
              {t("delete")}
            </DropdownMenuItem>
          </DropdownMenuContent>
        </DropdownMenu>
      </header>

      <AlertDialog open={deleteOpen} onOpenChange={setDeleteOpen}>
        <AlertDialogContent>
          <AlertDialogHeader>
            <AlertDialogTitle>{t("toolbar.deleteTitle")}</AlertDialogTitle>
            <AlertDialogDescription>{t("toolbar.deleteDescription")}</AlertDialogDescription>
          </AlertDialogHeader>
          <AlertDialogFooter>
            <AlertDialogCancel>{t("toolbar.cancel")}</AlertDialogCancel>
            <AlertDialogAction
              variant="destructive"
              onClick={() => {
                setDeleteOpen(false);
                void onDelete();
              }}
            >
              {t("delete")}
            </AlertDialogAction>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>
    </>
  );
}
