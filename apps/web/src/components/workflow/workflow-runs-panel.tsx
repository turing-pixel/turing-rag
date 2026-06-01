"use client";

import { useTranslations } from "next-intl";

import { WorkflowStudioPanelShell } from "@/components/workflow/workflow-studio-panel-shell";
import { Badge } from "@/components/ui/badge";
import {
  Item,
  ItemActions,
  ItemContent,
  ItemGroup,
  ItemTitle,
} from "@/components/ui/item";
import { ScrollArea } from "@/components/ui/scroll-area";
import { Link } from "@/i18n/navigation";

export interface WorkflowRunListItem {
  uuid: string;
  status: string;
  created_at: string;
}

export interface WorkflowRunsPanelProps {
  runs: WorkflowRunListItem[];
  onClose: () => void;
}

export function WorkflowRunsPanel({ runs, onClose }: WorkflowRunsPanelProps) {
  const t = useTranslations("dashboard.workflows");

  return (
    <WorkflowStudioPanelShell title={t("runs")} onClose={onClose}>
      <ScrollArea className="h-full">
        <div className="px-3 py-3">
          <p className="mb-3 text-xs text-muted-foreground">{t("toolbar.runsDescription")}</p>
          <ItemGroup>
            {runs.length === 0 ? (
              <p className="text-sm text-muted-foreground">{t("toolbar.noRuns")}</p>
            ) : (
              runs.map((r) => (
                <Item key={r.uuid} variant="outline" size="sm" asChild>
                  <Link href={`/dashboard/workflows/runs/${r.uuid}`}>
                    <ItemContent>
                      <ItemTitle>{new Date(r.created_at).toLocaleString()}</ItemTitle>
                    </ItemContent>
                    <ItemActions>
                      <Badge variant="outline">{r.status}</Badge>
                    </ItemActions>
                  </Link>
                </Item>
              ))
            )}
          </ItemGroup>
        </div>
      </ScrollArea>
    </WorkflowStudioPanelShell>
  );
}
