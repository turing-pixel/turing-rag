"use client";

import { useTranslations } from "next-intl";
import {
  BarChart3,
  BookOpen,
  Check,
  ChevronLeft,
  Headphones,
  Library,
  Scale,
} from "lucide-react";
import type { LucideIcon } from "lucide-react";

import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { RadioGroup, RadioGroupItem } from "@/components/ui/radio-group";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { Separator } from "@/components/ui/separator";
import { Spinner } from "@/components/ui/spinner";
import { Link } from "@/i18n/navigation";
import { cn } from "@/lib/utils";
import type { WorkflowTemplate } from "@/lib/workflow";

const CATEGORY_ICONS: Record<string, LucideIcon> = {
  legal: Scale,
  content: BookOpen,
  support: Headphones,
  analytics: BarChart3,
  operations: Library,
};

interface KnowledgeBaseOption {
  uuid: string;
  name: string;
}

export interface WorkflowCreateViewProps {
  templates: WorkflowTemplate[];
  knowledgeBases: KnowledgeBaseOption[];
  llmConfigs: Array<{ id: number; name: string; provider: string; model: string }>;
  templateKey: string;
  name: string;
  selectedKb: string[];
  llmConfigId: string;
  saving: boolean;
  onTemplateChange: (key: string) => void;
  onNameChange: (name: string) => void;
  onLlmChange: (id: string) => void;
  onToggleKb: (uuid: string) => void;
  onCancel: () => void;
  onSubmit: () => void;
}

export function WorkflowCreateView({
  templates,
  knowledgeBases,
  llmConfigs,
  templateKey,
  name,
  selectedKb,
  llmConfigId,
  saving,
  onTemplateChange,
  onNameChange,
  onLlmChange,
  onToggleKb,
  onCancel,
  onSubmit,
}: WorkflowCreateViewProps) {
  const t = useTranslations("dashboard.workflows");
  const tNew = useTranslations("dashboard.workflows.newPage");

  const canSubmit = Boolean(templateKey && name.trim() && !saving);

  return (
    <div className="space-y-6">
      <div className="space-y-3">
        <Link
          href="/dashboard/workflows"
          className="inline-flex w-fit items-center gap-1 text-sm text-muted-foreground transition-colors hover:text-foreground"
        >
          <ChevronLeft className="size-4" aria-hidden />
          {tNew("back")}
        </Link>
        <h1 className="text-2xl font-semibold tracking-tight">{t("new")}</h1>
      </div>

      <div className="grid gap-6 lg:grid-cols-[minmax(0,1fr)_minmax(280px,360px)] lg:items-start">
        <section aria-labelledby="workflow-template-heading" className="min-w-0 space-y-3">
          <h2
            id="workflow-template-heading"
            className="text-sm font-medium text-muted-foreground"
          >
            {t("selectTemplate")}
          </h2>

          <RadioGroup
            value={templateKey}
            onValueChange={onTemplateChange}
            className="gap-2"
          >
            {templates.map((tpl) => {
              const Icon = CATEGORY_ICONS[tpl.category] ?? BookOpen;
              const selected = templateKey === tpl.key;

              return (
                <label
                  key={tpl.key}
                  htmlFor={`tpl-${tpl.key}`}
                  className={cn(
                    "flex cursor-pointer gap-3 rounded-lg border px-3.5 py-3 transition-colors",
                    selected
                      ? "border-primary bg-primary/5"
                      : "border-border hover:bg-muted/40"
                  )}
                >
                  <div
                    className={cn(
                      "flex size-9 shrink-0 items-center justify-center rounded-md text-muted-foreground",
                      selected && "text-primary"
                    )}
                  >
                    <Icon className="size-4" aria-hidden />
                  </div>

                  <div className="min-w-0 flex-1">
                    <p className="font-medium leading-snug">{tpl.name}</p>
                    {tpl.description ? (
                      <p className="mt-0.5 line-clamp-2 text-sm text-muted-foreground">
                        {tpl.description}
                      </p>
                    ) : null}
                  </div>

                  <div className="flex shrink-0 items-center">
                    <RadioGroupItem
                      id={`tpl-${tpl.key}`}
                      value={tpl.key}
                      className="sr-only"
                    />
                    <span
                      className={cn(
                        "flex size-4 items-center justify-center rounded-full border",
                        selected
                          ? "border-primary bg-primary text-primary-foreground"
                          : "border-muted-foreground/35"
                      )}
                      aria-hidden
                    >
                      {selected ? <Check className="size-2.5" strokeWidth={3} /> : null}
                    </span>
                  </div>
                </label>
              );
            })}
          </RadioGroup>
        </section>

        <aside className="lg:sticky lg:top-6">
          <form
            onSubmit={(e) => {
              e.preventDefault();
              onSubmit();
            }}
            className="rounded-lg border bg-card"
          >
            <div className="border-b px-4 py-3">
              <h2 className="text-sm font-medium">{tNew("configuration")}</h2>
            </div>

            <div className="space-y-4 px-4 py-4">
              <div className="space-y-1.5">
                <Label htmlFor="workflow-name">{t("name")}</Label>
                <Input
                  id="workflow-name"
                  value={name}
                  onChange={(e) => onNameChange(e.target.value)}
                  autoComplete="off"
                  required
                />
              </div>

              <div className="space-y-1.5">
                <Label htmlFor="workflow-llm">{t("toolbar.llm")}</Label>
                <Select
                  value={llmConfigId || "default"}
                  onValueChange={(value) =>
                    onLlmChange(value === "default" ? "" : value)
                  }
                >
                  <SelectTrigger id="workflow-llm" className="w-full">
                    <SelectValue />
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
              </div>

              <div className="space-y-1.5">
                <Label>{t("knowledgeBases")}</Label>
                {knowledgeBases.length === 0 ? (
                  <p className="text-sm text-muted-foreground">{t("noKnowledgeBases")}</p>
                ) : (
                  <div className="flex flex-wrap gap-1.5">
                    {knowledgeBases.map((kb) => {
                      const active = selectedKb.includes(kb.uuid);
                      return (
                        <button
                          key={kb.uuid}
                          type="button"
                          onClick={() => onToggleKb(kb.uuid)}
                          className={cn(
                            "inline-flex max-w-full rounded-md border px-2.5 py-1 text-sm transition-colors",
                            active
                              ? "border-primary bg-primary/10"
                              : "border-border text-muted-foreground hover:text-foreground"
                          )}
                          aria-pressed={active}
                        >
                          <span className="truncate">{kb.name}</span>
                        </button>
                      );
                    })}
                  </div>
                )}
              </div>
            </div>

            <Separator />

            <div className="flex gap-2 px-4 py-3">
              <Button
                type="button"
                variant="ghost"
                className="flex-1"
                onClick={onCancel}
                disabled={saving}
              >
                {t("toolbar.cancel")}
              </Button>
              <Button type="submit" className="flex-1" disabled={!canSubmit}>
                {saving ? <Spinner className="size-4" /> : t("save")}
              </Button>
            </div>
          </form>
        </aside>
      </div>
    </div>
  );
}
