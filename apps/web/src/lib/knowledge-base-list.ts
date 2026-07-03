/** Row shape for GET /api/knowledge-base (list endpoint). */
export interface KnowledgeBaseListItem {
  uuid: string;
  name: string;
  description: string | null;
  icon?: string | null;
  icon_color?: string | null;
  is_system?: boolean;
  can_write?: boolean;
  created_at: string;
  updated_at: string;
  document_count: number;
}

export function knowledgeBaseDocumentCount(
  item: Pick<KnowledgeBaseListItem, "document_count"> & {
    documents?: unknown[];
  }
): number {
  if (typeof item.document_count === "number" && Number.isFinite(item.document_count)) {
    return Math.max(0, Math.trunc(item.document_count));
  }
  return Array.isArray(item.documents) ? item.documents.length : 0;
}
