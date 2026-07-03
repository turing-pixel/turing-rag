import {
  knowledgeBaseDocumentCount,
  type KnowledgeBaseListItem,
} from "@/lib/knowledge-base-list";

describe("knowledge-base-list", () => {
  const listRow: KnowledgeBaseListItem = {
    uuid: "01ARZ3NDEKTSV4RRFFQ69G5FAV",
    name: "Demo",
    description: null,
    created_at: "2026-01-01T00:00:00.000Z",
    updated_at: "2026-01-02T00:00:00.000Z",
    document_count: 7,
  };

  it("uses document_count from list API", () => {
    expect(knowledgeBaseDocumentCount(listRow)).toBe(7);
  });

  it("clamps negative document_count to zero", () => {
    expect(
      knowledgeBaseDocumentCount({ ...listRow, document_count: -3 })
    ).toBe(0);
  });

  it("falls back to documents.length for legacy payloads", () => {
    expect(
      knowledgeBaseDocumentCount({
        ...listRow,
        document_count: undefined as unknown as number,
        documents: [{ id: 1 }, { id: 2 }],
      })
    ).toBe(2);
  });

  it("returns zero when count and documents are missing", () => {
    expect(
      knowledgeBaseDocumentCount({
        ...listRow,
        document_count: undefined as unknown as number,
      })
    ).toBe(0);
  });
});
