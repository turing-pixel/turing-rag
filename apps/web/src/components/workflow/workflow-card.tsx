"use client";

import { useState } from "react";
import { useTranslations } from "next-intl";
import {
  ArrowUpRight,
  History,
  Loader2,
  MoreHorizontal,
  Play,
  Trash2,
} from "lucide-react";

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
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuGroup,
  DropdownMenuItem,
  DropdownMenuLabel,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu";
import { Link } from "@/i18n/navigation";
import { WorkflowRunsSheet } from "@/components/workflow/workflow-runs-sheet";
import type { WorkflowDefinition } from "@/lib/workflow";

export interface WorkflowCardProps {
  workflow: WorkflowDefinition;
  running?: boolean;
  onRun: () => void | Promise<void>;
  onDelete: () => void | Promise<void>;
}

export function WorkflowCard({
  workflow,
  running = false,
  onRun,
  onDelete,
}: WorkflowCardProps) {
  const t = useTranslations("dashboard.workflows");
  const [deleteOpen, setDeleteOpen] = useState(false);
  const [runsOpen, setRunsOpen] = useState(false);

  const runStatus = workflow.last_run_status;
  const statusLabel =
    runStatus === "pending" ||
    runStatus === "running" ||
    runStatus === "completed" ||
    runStatus === "failed"
      ? t(`status.${runStatus}`)
      : runStatus;

  return (
    <>
      <Card className="group relative flex h-full flex-col">
        <DropdownMenu modal={false}>
          <DropdownMenuTrigger asChild>
            <Button
              type="button"
              variant="secondary"
              size="icon-sm"
              className="absolute right-3 top-3 z-10 size-8 opacity-100 sm:opacity-0 sm:group-hover:opacity-100 sm:group-focus-within:opacity-100 data-[state=open]:opacity-100"
              title={t("list.moreActions")}
              aria-label={t("list.actionsAria", { name: workflow.name })}
              onPointerDown={(e) => e.stopPropagation()}
            >
              <MoreHorizontal className="size-4" />
            </Button>
          </DropdownMenuTrigger>
          <DropdownMenuContent align="end" side="bottom" sideOffset={8} className="min-w-48">
            <DropdownMenuLabel className="max-w-48 truncate font-normal">
              {workflow.name}
            </DropdownMenuLabel>
            <DropdownMenuSeparator />
            <DropdownMenuGroup>
              <DropdownMenuItem asChild>
                <Link href={`/dashboard/workflows/${workflow.uuid}`}>
                  <ArrowUpRight className="size-4" />
                  {t("list.open")}
                </Link>
              </DropdownMenuItem>
              <DropdownMenuItem
                disabled={running}
                onSelect={(e) => {
                  e.preventDefault();
                  void onRun();
                }}
              >
                {running ? (
                  <Loader2 className="size-4 animate-spin" />
                ) : (
                  <Play className="size-4" />
                )}
                {t("run")}
              </DropdownMenuItem>
              <DropdownMenuItem
                onSelect={(e) => {
                  e.preventDefault();
                  setRunsOpen(true);
                }}
              >
                <History className="size-4" />
                {t("runs")}
              </DropdownMenuItem>
            </DropdownMenuGroup>
            <DropdownMenuSeparator />
            <DropdownMenuGroup>
              <DropdownMenuItem
                variant="destructive"
                onSelect={(e) => {
                  e.preventDefault();
                  setDeleteOpen(true);
                }}
              >
                <Trash2 className="size-4" />
                {t("delete")}
              </DropdownMenuItem>
            </DropdownMenuGroup>
          </DropdownMenuContent>
        </DropdownMenu>

        <Link
          href={`/dashboard/workflows/${workflow.uuid}`}
          className="flex flex-1 flex-col transition-colors hover:border-primary/40"
        >
          <CardHeader className="pb-2 pr-12">
            <CardTitle className="line-clamp-2 text-base">{workflow.name}</CardTitle>
            <p className="text-xs text-muted-foreground">{workflow.template_key}</p>
          </CardHeader>
          <CardContent className="flex flex-1 items-end">
            {statusLabel ? (
              <Badge variant="secondary">{statusLabel}</Badge>
            ) : (
              <span className="text-xs text-muted-foreground">-</span>
            )}
          </CardContent>
        </Link>
      </Card>

      <WorkflowRunsSheet
        open={runsOpen}
        onOpenChange={setRunsOpen}
        workflowUuid={workflow.uuid}
        workflowName={workflow.name}
      />

      <AlertDialog open={deleteOpen} onOpenChange={setDeleteOpen}>
        <AlertDialogContent>
          <AlertDialogHeader>
            <AlertDialogTitle>{t("toolbar.deleteTitle")}</AlertDialogTitle>
            <AlertDialogDescription>{t("toolbar.deleteDescription")}</AlertDialogDescription>
          </AlertDialogHeader>
          <AlertDialogFooter>
            <AlertDialogCancel>{t("toolbar.cancel")}</AlertDialogCancel>
            <AlertDialogAction
              className="bg-destructive text-destructive-foreground hover:bg-destructive/90"
              onClick={async () => {
                await onDelete();
                setDeleteOpen(false);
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
