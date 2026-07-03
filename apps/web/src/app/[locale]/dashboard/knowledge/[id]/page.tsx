"use client";

import { useParams } from "next/navigation";
import { useState, useCallback, useEffect } from "react";
import { useRouter } from "@/i18n/navigation";
import { useTranslations } from "next-intl";
import { toast } from "sonner";
import { DocumentList } from "@/components/knowledge-base/document-list";
import { useDocumentUpload } from "@/components/knowledge-base/document-upload-provider";
import { Button } from "@/components/ui/button";
import { api } from "@/lib/api";
import type { KnowledgeBaseDetail } from "@/lib/knowledge-base-detail";
import { chatUrlWithKnowledgeBases } from "@/lib/start-chat";
import { MessageSquare, PlusIcon } from "lucide-react";
import { DashboardPageContainer } from "@/components/layout/dashboard-page-container";

export default function KnowledgeBasePage() {
  const params = useParams();
  const router = useRouter();
  const t = useTranslations("knowledgePage");
  const knowledgeBaseUuid = params.id as string;
  const [refreshKey, setRefreshKey] = useState(0);
  const [kbDetail, setKbDetail] = useState<KnowledgeBaseDetail | null>(null);
  const { openDocumentUpload, registerDocumentUploadComplete } =
    useDocumentUpload();

  useEffect(() => {
    return registerDocumentUploadComplete(knowledgeBaseUuid, () => {
      setRefreshKey((prev) => prev + 1);
    });
  }, [knowledgeBaseUuid, registerDocumentUploadComplete]);

  useEffect(() => {
    void (async () => {
      try {
        const data = await api.get<KnowledgeBaseDetail>(
          `/api/knowledge-base/${knowledgeBaseUuid}`
        );
        setKbDetail(data);
      } catch {
        setKbDetail(null);
      }
    })();
  }, [knowledgeBaseUuid, refreshKey]);

  const handleUploadComplete = useCallback(() => {
    setRefreshKey((prev) => prev + 1);
  }, []);

  const handleStartChat = useCallback(() => {
    router.push(chatUrlWithKnowledgeBases(knowledgeBaseUuid));
  }, [knowledgeBaseUuid, router]);

  return (
    <DashboardPageContainer className="space-y-8">
        <header className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
          <h1 className="text-2xl font-semibold tracking-tight">
            {kbDetail?.name ?? t("detailHeading")}
          </h1>
          <div className="flex flex-wrap items-center gap-2">
            <Button
              type="button"
              variant="outline"
              className="gap-2"
              onClick={handleStartChat}
            >
              <MessageSquare className="h-4 w-4" />
              {t("enterChat")}
            </Button>
            {kbDetail?.can_write !== false ? (
              <Button
                type="button"
                className="gap-2"
                onClick={() =>
                  openDocumentUpload(knowledgeBaseUuid, {
                    onComplete: handleUploadComplete,
                  })
                }
              >
                <PlusIcon className="h-4 w-4" />
                {t("addDocument")}
              </Button>
            ) : null}
          </div>
        </header>

        {kbDetail?.can_write === false ? (
          <p className="text-sm text-muted-foreground">{t("readOnlyHint")}</p>
        ) : null}

        <DocumentList
          knowledgeBaseUuid={knowledgeBaseUuid}
          canWrite={kbDetail?.can_write !== false}
          refreshToken={refreshKey}
        />
    </DashboardPageContainer>
  );
}
