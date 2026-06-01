"use client";

import { CalendarClock } from "lucide-react";
import { useTranslations } from "next-intl";

import { WorkflowStudioPanelShell } from "@/components/workflow/workflow-studio-panel-shell";
import { Button } from "@/components/ui/button";
import { Field, FieldGroup, FieldLabel } from "@/components/ui/field";
import { Input } from "@/components/ui/input";
import {
  Item,
  ItemContent,
  ItemDescription,
  ItemTitle,
} from "@/components/ui/item";
import { ScrollArea } from "@/components/ui/scroll-area";
import type { WorkflowSchedule, WorkflowWebhook } from "@/lib/workflow";

export interface WorkflowAutomationPanelProps {
  webhooks: WorkflowWebhook[];
  schedules: WorkflowSchedule[];
  webhookUrl: string;
  onWebhookUrlChange: (url: string) => void;
  cronExpr: string;
  onCronExprChange: (expr: string) => void;
  onAddWebhook: () => void | Promise<void>;
  onAddSchedule: () => void | Promise<void>;
  onClose: () => void;
}

export function WorkflowAutomationPanel({
  webhooks,
  schedules,
  webhookUrl,
  onWebhookUrlChange,
  cronExpr,
  onCronExprChange,
  onAddWebhook,
  onAddSchedule,
  onClose,
}: WorkflowAutomationPanelProps) {
  const t = useTranslations("dashboard.workflows");

  return (
    <WorkflowStudioPanelShell title={t("toolbar.automation")} onClose={onClose}>
      <ScrollArea className="h-full">
        <div className="px-3 py-3">
          <p className="mb-4 text-xs text-muted-foreground">
            {t("toolbar.automationDescription")}
          </p>
          <FieldGroup>
            <Field>
              <FieldLabel>{t("webhooks")}</FieldLabel>
              <div className="flex gap-2">
                <Input
                  placeholder="https://..."
                  value={webhookUrl}
                  onChange={(e) => onWebhookUrlChange(e.target.value)}
                />
                <Button variant="secondary" onClick={() => void onAddWebhook()}>
                  {t("addWebhook")}
                </Button>
              </div>
              {webhooks.map((h) => (
                <ItemDescription key={h.id}>{h.url}</ItemDescription>
              ))}
            </Field>
            <Field>
              <FieldLabel>{t("schedules")}</FieldLabel>
              <Input
                value={cronExpr}
                onChange={(e) => onCronExprChange(e.target.value)}
              />
              <Button variant="secondary" onClick={() => void onAddSchedule()}>
                <CalendarClock />
                {t("addSchedule")}
              </Button>
              {schedules.map((s) => (
                <Item key={s.uuid} variant="outline" size="sm">
                  <ItemContent>
                    <ItemTitle>{s.name}</ItemTitle>
                    <ItemDescription>{s.cron_expression}</ItemDescription>
                    {s.next_run_at ? (
                      <ItemDescription>
                        {t("toolbar.nextRun")}: {new Date(s.next_run_at).toLocaleString()}
                      </ItemDescription>
                    ) : null}
                  </ItemContent>
                </Item>
              ))}
            </Field>
          </FieldGroup>
        </div>
      </ScrollArea>
    </WorkflowStudioPanelShell>
  );
}
