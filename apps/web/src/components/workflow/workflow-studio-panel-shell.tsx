"use client";

import { X } from "lucide-react";
import { useTranslations } from "next-intl";

import { Button } from "@/components/ui/button";
import { cn } from "@/lib/utils";

export interface WorkflowStudioPanelShellProps {
  title: string;
  onClose: () => void;
  children: React.ReactNode;
  className?: string;
}

export function WorkflowStudioPanelShell({
  title,
  onClose,
  children,
  className,
}: WorkflowStudioPanelShellProps) {
  const t = useTranslations("dashboard.workflows");

  return (
    <aside
      className={cn(
        "flex h-full min-h-0 w-full min-w-0 flex-col overflow-hidden bg-background",
        className
      )}
    >
      <div className="flex shrink-0 items-center justify-between gap-2 border-b px-3 py-2.5">
        <p className="text-sm font-medium">{title}</p>
        <Button
          type="button"
          variant="ghost"
          size="icon-sm"
          onClick={onClose}
          aria-label={t("dock.close")}
        >
          <X className="size-4" />
        </Button>
      </div>
      <div className="min-h-0 flex-1 overflow-hidden">{children}</div>
    </aside>
  );
}
