import type { DocumentProcessingTask } from "@/lib/document-list-processing";

export const DEFAULT_KB_DOCUMENTS_PAGE_SIZE = 50;

export interface KnowledgeBaseDocumentListItem {
  id: number;
  file_name: string;
  file_size: number;
  content_type: string;
  knowledge_base_uuid: string;
  created_at: string;
  updated_at: string;
  latest_task?: DocumentProcessingTask | null;
}

export interface KnowledgeBaseDocumentListPage {
  items: KnowledgeBaseDocumentListItem[];
  total: number;
  skip: number;
  limit: number;
}

export function buildKbDocumentsPath(
  knowledgeBaseUuid: string,
  params: { skip: number; limit: number; q?: string }
): string {
  const search = new URLSearchParams();
  search.set("skip", String(params.skip));
  search.set("limit", String(params.limit));
  const query = params.q?.trim();
  if (query) {
    search.set("q", query);
  }
  return `/api/knowledge-base/${knowledgeBaseUuid}/documents?${search.toString()}`;
}

export function listItemToDocumentRow(
  item: KnowledgeBaseDocumentListItem
): {
  id: number;
  file_name: string;
  file_path: string;
  file_size: number;
  content_type: string;
  created_at: string;
  processing_tasks: DocumentProcessingTask[];
} {
  const tasks = item.latest_task ? [item.latest_task] : [];
  return {
    id: item.id,
    file_name: item.file_name,
    file_path: "",
    file_size: item.file_size,
    content_type: item.content_type,
    created_at: item.created_at,
    processing_tasks: tasks,
  };
}
