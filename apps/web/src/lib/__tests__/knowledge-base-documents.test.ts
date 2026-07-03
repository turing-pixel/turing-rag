import {
  buildKbDocumentsPath,
  DEFAULT_KB_DOCUMENTS_PAGE_SIZE,
  listItemToDocumentRow,
} from "@/lib/knowledge-base-documents";

describe("knowledge-base-documents", () => {
  it("builds paginated documents URL", () => {
    expect(
      buildKbDocumentsPath("01ARZ3NDEKTSV4RRFFQ69G5FAV", {
        skip: 50,
        limit: DEFAULT_KB_DOCUMENTS_PAGE_SIZE,
        q: "report",
      })
    ).toBe(
      "/api/knowledge-base/01ARZ3NDEKTSV4RRFFQ69G5FAV/documents?skip=50&limit=50&q=report"
    );
  });

  it("maps latest_task to processing_tasks array", () => {
    const row = listItemToDocumentRow({
      id: 1,
      file_name: "a.pdf",
      file_size: 10,
      content_type: "application/pdf",
      knowledge_base_uuid: "01ARZ3NDEKTSV4RRFFQ69G5FAV",
      created_at: "2026-01-01T00:00:00.000Z",
      updated_at: "2026-01-02T00:00:00.000Z",
      latest_task: {
        id: 9,
        status: "processing",
        progress: 40,
        progress_message: null,
        error_message: null,
      },
    });
    expect(row.processing_tasks).toHaveLength(1);
    expect(row.processing_tasks[0].id).toBe(9);
  });
});
